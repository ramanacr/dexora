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
from pathlib import Path
import argparse, json, sys, tempfile

from . import core, index, transform

MIN_SCORE = 0.5
MIN_MARGIN = 0.25
CONTEXT_WINDOW = 6  # instructions after a call site whose strings describe how the result is used
WEIGHTS = {'shape': 0.25, 'strings': 0.25, 'call_context': 0.5}
require = core.require
Rejected = core.Rejected


def _member(m):
    return f"{m['class']}->{m['descriptor']}"


def _params(descriptor):
    return descriptor[descriptor.index('('):]


def _jaccard(a, b):
    return 1.0 if not a and not b else len(a & b) / len(a | b)


def methods(con):
    """All methods with semantic features: own strings and call-site context strings."""
    rows = con.execute('SELECT id, class, name, descriptor, returns, shape FROM methods ORDER BY class, descriptor').fetchall()
    ms = [dict(zip(('id', 'class', 'name', 'descriptor', 'returns', 'shape'), r)) for r in rows]
    for m in ms:
        m['strings'] = {t for (t,) in con.execute("SELECT target FROM refs WHERE method_id=? AND kind='string'", (m['id'],))}
    by_member = {_member(m): m for m in ms}
    for m in ms:
        ctx = set()
        for caller, idx in con.execute("SELECT method_id, idx FROM refs WHERE kind='invoke' AND target=?", (_member(m),)):
            ctx |= {t for (t,) in con.execute("SELECT target FROM refs WHERE method_id=? AND kind='string' AND idx>? AND idx<=?",
                                               (caller, idx, idx + CONTEXT_WINDOW))}
        m['call_context'] = ctx
    return ms, by_member


def score(a, b):
    return round(WEIGHTS['shape'] * (a['shape'] == b['shape']) + WEIGHTS['strings'] * _jaccard(a['strings'], b['strings'])
                 + WEIGHTS['call_context'] * _jaccard(a['call_context'], b['call_context']), 4)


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
