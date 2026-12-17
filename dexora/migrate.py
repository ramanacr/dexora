"""P5: cross-version spec migration and benchmark.

A spec written against fixture v1 is carried to fixture v2, where methods may be renamed, moved
behind helpers, or joined by look-alike decoys. Three strategies are compared per operation target:

- `pinned`:      the v1 class+descriptor of the resolved method (what a name-based patch does).
- `selector`:    the spec's own selector, unchanged.
- `fingerprint`: precondition-filtered semantic fingerprint matching. Candidates on v2 must have
                 the same return type and parameter list and must satisfy the operation's
                 precondition; they are scored by opcode shape, used strings and call-site context
                 (strings used within CONTEXT_WINDOW instructions after each call to the method),
                 and the best must be unique, score >= MIN_SCORE and lead by >= MIN_MARGIN.

Each outcome is `correct`, `wrong` (resolved to a method other than the ground truth) or `rejected`
(failed closed). `wrong` is the outcome that must never happen.
"""
from collections import Counter
from functools import lru_cache
from pathlib import Path
import argparse, json, math, re, sys, tempfile

from . import core, index, transform

MIN_SCORE = 0.5
MIN_MARGIN = 0.25
CONTEXT_WINDOW = 6  # instructions after a call site whose strings describe how the result is used
WEIGHTS = {'shape': 0.25, 'strings': 0.25, 'call_context': 0.5}
# P7 generic (op-free) matcher. Set on calibration pairs only; see docs/P7-BENCHMARK.md.
GENERIC_WEIGHTS = {'shape': 0.25, 'strings': 0.25, 'call_context': 0.25, 'api': 0.25, 'literals': 0.25}
# A numeric literal operand (`v0, 0x7`, `v1, p2, -0x1L`); `0x7fXXXXXX` resource IDs are excluded (they shift).
_LITERAL = re.compile(r', (-?0x[0-9a-fA-F]+L?)$')
_RES_ID = re.compile(r'^0x7f[0-9a-fA-F]{6}$')
API_PREFIXES = ('Landroid/', 'Landroidx/', 'Ljava/', 'Ljavax/', 'Lkotlin/')
NGRAM = 3
_OBJ = re.compile(r'\[*L[^;]+;')
require = core.require
Rejected = core.Rejected


def _member(m):
    return f"{m['class']}->{m['descriptor']}"


def _params(descriptor):
    return descriptor[descriptor.index('('):]


def _jaccard(a, b):
    return 1.0 if not a and not b else len(a & b) / len(a | b)


@lru_cache(maxsize=None)
def normalize_type(t, keep):
    """`L` for an object type that looks R8-obfuscated (every path segment at most 2 chars) and is not kept."""
    dims = len(t) - len(t.lstrip('['))
    base = t[dims:]
    if not base.startswith('L') or base in keep:
        return t
    return '[' * dims + 'L' if all(len(seg) <= 2 for seg in base[1:-1].split('/')) else t


@lru_cache(maxsize=None)
def normalize_descriptor(desc, keep):
    """Normalise every object type in a `(params)ret` descriptor (a leading method name is dropped)."""
    desc = desc[desc.index('('):]
    return _OBJ.sub(lambda m: normalize_type(m[0], keep), desc)


def features(con, keep=frozenset()):
    """All methods with semantic features: strings, call-site context strings, opcode histogram and n-grams,
    framework/library callees, access flags and the obfuscation-normalised descriptor. Set-based SQL only."""
    rows = con.execute('SELECT id, class, name, descriptor, returns, shape, access, instruction_count FROM methods '
                       'ORDER BY class, descriptor').fetchall()
    ms = [dict(zip(('id', 'class', 'name', 'descriptor', 'returns', 'shape', 'access', 'instruction_count'), r)) for r in rows]
    by_id = {m['id']: m for m in ms}
    for m in ms:
        m['strings'], m['call_context'], m['api_callees'] = set(), set(), set()
        m['norm_desc'] = normalize_descriptor(m['descriptor'], keep)
    for mid, t in con.execute("SELECT method_id, target FROM refs WHERE kind='string'"):
        by_id[mid]['strings'].add(t)
    for mid, t in con.execute("SELECT method_id, target FROM refs WHERE kind='invoke'"):
        if t.startswith(API_PREFIXES):
            by_id[mid]['api_callees'].add(t)
    by_member = {_member(m): m for m in ms}
    for callee, t in con.execute("SELECT r.target, s.target FROM refs r JOIN refs s ON s.method_id=r.method_id "
                                 "AND s.kind='string' AND s.idx>r.idx AND s.idx<=r.idx+? WHERE r.kind='invoke'",
                                 (CONTEXT_WINDOW,)):
        if callee in by_member:
            by_member[callee]['call_context'].add(t)
    ops, lits = {}, {}
    for mid, op, operands in con.execute('SELECT method_id, opcode, operands FROM instructions ORDER BY method_id, idx'):
        ops.setdefault(mid, []).append(op)
        lit = _LITERAL.search(operands)
        if lit and not _RES_ID.match(lit[1]):
            lits.setdefault(mid, []).append(lit[1])
    for m in ms:
        seq = ops.get(m['id'], [])
        m['opcodes'] = Counter(seq)
        m['ngrams'] = Counter(tuple(seq[i:i + NGRAM]) for i in range(len(seq) - NGRAM + 1))
        m['api_callees'] = frozenset(m['api_callees'])
        m['literals'] = Counter(lits.get(m['id'], ()))
    return ms, by_member


methods = features  # P5 callers


def score(a, b):
    return round(WEIGHTS['shape'] * (a['shape'] == b['shape']) + WEIGHTS['strings'] * _jaccard(a['strings'], b['strings'])
                 + WEIGHTS['call_context'] * _jaccard(a['call_context'], b['call_context']), 4)


def _cosine(a, b):
    if not a and not b:
        return 1.0
    dot = sum(v * b.get(k, 0) for k, v in a.items())
    na, nb = math.sqrt(sum(v * v for v in a.values())), math.sqrt(sum(v * v for v in b.values()))
    return dot / (na * nb) if na and nb else 0.0


def _multiset_jaccard(a, b):
    if not a and not b:
        return 1.0
    keys = a.keys() | b.keys()
    return sum(min(a.get(k, 0), b.get(k, 0)) for k in keys) / sum(max(a.get(k, 0), b.get(k, 0)) for k in keys)


_SIMS = (('strings', _jaccard), ('call_context', _jaccard), ('api', _jaccard), ('literals', _multiset_jaccard))


def feature_sims(a, b):
    """Per-feature similarity; None for a feature empty on both sides (absence of evidence, not agreement)."""
    out = {'shape': 0.5 * _cosine(a['opcodes'], b['opcodes']) + 0.5 * _multiset_jaccard(a['ngrams'], b['ngrams'])}
    for key, sim in _SIMS:
        x, y = (a['api_callees'], b['api_callees']) if key == 'api' else (a[key], b[key])
        out[key] = sim(x, y) if (x or y) else None
    return out


def weighted(sims, weights=None):
    """Weighted mean over the features present (non-None)."""
    w = weights or GENERIC_WEIGHTS
    parts = [(w[k], v) for k, v in sims.items() if v is not None]
    total = sum(wt for wt, _ in parts)
    return round(sum(wt * v for wt, v in parts) / total, 4) if total else 0.0


def generic_score(a, b):
    """Weighted similarity over the evidence present. A feature empty on both sides (no strings, no call context,
    no API callees, no literals) is absence of evidence, not agreement: it drops out of the weighted average."""
    return weighted(feature_sims(a, b))


_IDENTITY = (('strings', _jaccard), ('call_context', _jaccard), ('literals', _multiset_jaccard))


def identity_score(a, b):
    """Agreement on the features that identify a method (strings, call-site context, literals), over the ones
    present on either side; None when neither side has any. Shape and API calls are shared by look-alikes."""
    w = GENERIC_WEIGHTS
    parts = [(w[k], sim(a[k], b[k])) for k, sim in _IDENTITY if a[k] or b[k]]
    return round(sum(x * v for x, v in parts) / sum(x for x, _ in parts), 4) if parts else None


def match_method(old, new_methods, *, keep=frozenset()):
    """Op-free P7 matcher: hard filter on the obfuscation-normalised descriptor (return + parameters), then a
    unique best score >= MIN_SCORE leading by >= MIN_MARGIN, whose identity evidence (if either side has any)
    also agrees at >= MIN_SCORE. Returns (method, evidence) or (None, evidence)."""
    want = normalize_descriptor(old['descriptor'], keep)
    cands = {_member(m): m for m in new_methods if normalize_descriptor(m['descriptor'], keep) == want}
    ranked = sorted(((generic_score(old, m), mem) for mem, m in cands.items()), key=lambda x: (-x[0], x[1]))
    evidence = {'candidates': [{'member': mem, 'score': s, 'identity': identity_score(old, cands[mem])}
                               for s, mem in ranked[:5]], 'candidate_count': len(ranked)}
    if not ranked or ranked[0][0] < MIN_SCORE or (len(ranked) > 1 and ranked[0][0] - ranked[1][0] < MIN_MARGIN):
        return None, evidence
    ident = evidence['candidates'][0]['identity']
    if ident is not None and ident < MIN_SCORE:
        return None, evidence
    return cands[ranked[0][1]], evidence


CONTEXT_MIN_ANCHORS, CONTEXT_MIN_SHARE, CONTEXT_MAX_SIBLINGS = 2, 2 / 3, 40


def match_with_context(old, new_methods, *, siblings=(), keep=frozenset(), new_by_class=None, cache=None,
                       old_methods=None):
    """`match_method`, then anchor propagation for a rejected method: its sibling methods (same v1 class) that
    match confidently vote for a v2 class; with >= CONTEXT_MIN_ANCHORS anchors and a >= CONTEXT_MIN_SHARE majority,
    the method is matched again among that class's methods only, under the same score, margin and identity rules.
    A tie between look-alikes in different classes is decided by where the class went; a tie inside it is not.
    With `old_methods`, an answer is withdrawn when it confidently matches back to a different v1 method."""
    got, ev = match_method(old, new_methods, keep=keep)
    ev['context'] = ev['reverse'] = ev['kept_name'] = None
    if got is None and ev['candidates']:
        got = _by_context(old, new_methods, ev, siblings, keep, new_by_class, cache)
    if got is not None and old_methods is not None:
        back = match_method(got, old_methods, keep=keep)[0]
        if back is not None and _member(back) != _member(old):
            ev['reverse'] = _member(back)
            return None, ev
    return got, ev


def _by_context(old, new_methods, ev, siblings, keep, new_by_class, cache):
    cache = {} if cache is None else cache
    votes = {}
    for sib in sorted(siblings, key=_member)[:CONTEXT_MAX_SIBLINGS]:
        key = _member(sib)
        if key not in cache:
            cache[key] = match_method(sib, new_methods, keep=keep)[0]
        if cache[key] is not None:
            votes[cache[key]['class']] = votes.get(cache[key]['class'], 0) + 1
    anchors = sum(votes.values())
    if not votes:
        return None
    cls, n = max(sorted(votes.items()), key=lambda kv: kv[1])
    if n < CONTEXT_MIN_ANCHORS or n < CONTEXT_MIN_SHARE * anchors:
        return None
    pool = new_by_class.get(cls, []) if new_by_class is not None else [m for m in new_methods if m['class'] == cls]
    ev['context'] = {'class': cls, 'votes': n, 'anchors': anchors}
    got = match_method(old, pool, keep=keep)[0]
    if got is None and kept_name(old['name']):
        want = normalize_descriptor(old['descriptor'], keep)
        same = [m for m in pool if m['name'] == old['name'] and normalize_descriptor(m['descriptor'], keep) == want]
        if len(same) == 1:
            got = same[0]
            ev['kept_name'] = _member(got)
    return got


def kept_name(name):
    """A name the obfuscator left alone: R8 hands out 1-3 letter names, so a longer one (or a constructor /
    initializer) survived a keep rule or is not renamed. Only used inside a class the anchors already chose."""
    return name in ('<init>', '<clinit>') or len(name) >= 4


def _precondition(op, m):
    if op['op'] == 'set_boolean_return':
        return m['shape'] == f'const/4 0x{int(op["expect"])}|return'
    if op['op'] == 'replace_string_literal':
        return op['expect'] in m['strings']
    return True


def match_fingerprint(op, old, new_methods):
    """Return (method, evidence) on unique confident match, else (None, evidence)."""
    cands = [m for m in new_methods
             if m['returns'] == old['returns'] and _params(m['descriptor']) == _params(old['descriptor']) and _precondition(op, m)]
    ranked = sorted(((score(old, m), _member(m)) for m in cands), reverse=True)
    evidence = {'candidates': [{'member': mem, 'score': s} for s, mem in ranked]}
    if not ranked or ranked[0][0] < MIN_SCORE or (len(ranked) > 1 and ranked[0][0] - ranked[1][0] < MIN_MARGIN):
        return None, evidence
    return next(m for m in cands if _member(m) == ranked[0][1]), evidence


def _resolve(con, selector):
    try:
        t = transform.resolve(con, selector)
        return f"{t['class']}->{t['descriptor']}"
    except Rejected:
        return None


def _outcome(got, truth):
    return 'rejected' if got is None else ('correct' if got == truth else 'wrong')


def migrate_spec(spec, old_db, new_db):
    """Rewrite each method target of `spec` for the new version using fingerprints. Raises on any doubt."""
    transform.validate(spec)
    oc, nc = index.connect(old_db), index.connect(new_db)
    try:
        _, old_by = methods(oc)
        new_ms, _ = methods(nc)
        out = json.loads(json.dumps(spec))
        notes = []
        for op in out['operations']:
            if 'target' not in op:
                continue
            old_member = _resolve(oc, op['target'])
            require(old_member is not None, 'Spec does not resolve on the old version')
            m, ev = match_fingerprint(op, old_by[old_member], new_ms)
            require(m is not None, f'No confident match for {old_member}: {json.dumps(ev)}')
            keep = _resolve(nc, op['target']) == _member(m)
            if not keep:
                op['target'] = {'class': m['class'], 'descriptor': m['descriptor']}
            notes.append({'from': old_member, 'to': _member(m), 'selector': 'kept' if keep else 'pinned-to-new'})
        out['description'] = (spec.get('description', '') + ' [migrated]')[:500]
        return transform.validate(out), notes
    finally:
        oc.close(); nc.close()


def benchmark(specs, old_tree, new_tree, truth):
    """Evaluate strategies over every method target in `specs` ({name: spec}). Returns a report."""
    with tempfile.TemporaryDirectory() as t:
        old_db, new_db = Path(t) / 'old.db', Path(t) / 'new.db'
        index.build(old_tree, old_db); index.build(new_tree, new_db)
        oc, nc = index.connect(old_db), index.connect(new_db)
        try:
            _, old_by = methods(oc)
            new_ms, _ = methods(nc)
            cases = []
            for name in sorted(specs):
                for i, op in enumerate(specs[name]['operations']):
                    if 'target' not in op:
                        continue
                    old_member = _resolve(oc, op['target'])
                    require(old_member is not None, f'{name}#{i} does not resolve on the old version')
                    truth_member = truth[old_member]
                    old = old_by[old_member]
                    pinned = _resolve(nc, {'class': old['class'], 'descriptor': old['descriptor']})
                    if pinned and not _precondition(op, next(m for m in new_ms if _member(m) == pinned)):
                        pinned = None
                    selector = _resolve(nc, op['target'])
                    fp, ev = match_fingerprint(op, old, new_ms)
                    cases.append({'case': f'{name}#{i}', 'op': op['op'], 'v1': old_member, 'truth': truth_member,
                                  'pinned': _outcome(pinned, truth_member),
                                  'selector': _outcome(selector, truth_member),
                                  'fingerprint': _outcome(_member(fp) if fp else None, truth_member),
                                  'fingerprint_candidates': ev['candidates']})
        finally:
            oc.close(); nc.close()
        applied = {}
        for name in sorted(specs):
            try:
                migrated, notes = migrate_spec(specs[name], old_db, new_db)
                transform.run(migrated, new_tree, Path(t) / f'apply-{name}')
                applied[name] = {'status': 'APPLIED', 'notes': notes}
            except Rejected as e:
                applied[name] = {'status': 'REJECTED', 'reason': str(e)[:300]}
    summary = {}
    for s in ('pinned', 'selector', 'fingerprint'):
        n = {k: sum(c[s] == k for c in cases) for k in ('correct', 'wrong', 'rejected')}
        n['coverage'] = round(n['correct'] / len(cases), 4) if cases else 0.0
        summary[s] = n
    return {'cases': cases, 'summary': summary, 'migrated_specs': applied,
            'thresholds': {'min_score': MIN_SCORE, 'min_margin': MIN_MARGIN, 'context_window': CONTEXT_WINDOW, 'weights': WEIGHTS}}


def load_specs(paths):
    return {Path(p).stem: transform.load(p) for p in paths}


def main(argv=None):
    p = argparse.ArgumentParser(prog='python -m dexora.migrate', description=__doc__.split('\n')[0])
    p.add_argument('old', type=Path); p.add_argument('new', type=Path)
    p.add_argument('--truth', type=Path, required=True)
    p.add_argument('specs', nargs='+', type=Path)
    a = p.parse_args(argv)
    truth = json.loads(a.truth.read_text(encoding='utf-8'))['methods']
    print(json.dumps(benchmark(load_specs(a.specs), a.old, a.new, truth), indent=2, sort_keys=True))
    return 0


if __name__ == '__main__':
    sys.exit(main())
