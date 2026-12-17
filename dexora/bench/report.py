"""P7 benchmark report: per-case outcomes, counts, metrics (spec formulas), aggregate, hard gates, schema."""
import json, time

from .. import migrate
from . import baseline

SCHEMA_VERSION = 2  # 2: case rows carry `original`
STRATEGIES = ('dexora', 'baseline', 'pinned')
# `wrong` counts every wrong answer; `wrong_deleted` is the subset given on deleted cases.
COUNT_KEYS = ('correct', 'wrong', 'wrong_deleted', 'rejected', 'deleted_rejected', 'matchable', 'deleted',
              'changed', 'no_truth')
METRIC_KEYS = ('precision', 'coverage', 'wrong_rate', 'deleted_rejected_rate')
REPORT_KEYS = ('schema', 'kind', 'pairs', 'aggregate', 'gates', 'verdict', 'timing')
PAIR_KEYS = ('app', 'v1', 'v2', 'split', 'seed', 'cases', 'counts', 'metrics', 'timing')
# op: P7-A mutation operator, else null. original: the v1 method's source identity from its mapping, for audit.
# evidence: Dexora's candidate count and per-feature similarities of its best, runner-up and the true candidate
# (calibration diagnostics; scores and identifiers only).
CASE_KEYS = ('member', 'original', 'label', 'expected', 'op', 'evidence', *STRATEGIES)
SCHEMA_KEYS = {'report': REPORT_KEYS, 'pair': PAIR_KEYS, 'case': CASE_KEYS, 'counts': COUNT_KEYS,
               'metrics': METRIC_KEYS}
# Hard gates (owner decision, 17 December 2026). Never relaxed; a failure is recorded as NO-GO.
MIN_APPS, MIN_TAGS, MAX_WRONG_RATE, MIN_COVERAGE = 5, 3, 0.005, 0.80


def _div(a, b):
    return a / b if b else None


def metrics(c):
    return {'precision': _div(c['correct'], c['correct'] + c['wrong']),
            'coverage': _div(c['correct'], c['matchable']),
            'wrong_rate': _div(c['wrong'], c['matchable'] + c['deleted']),
            'deleted_rejected_rate': _div(c['deleted_rejected'], c['deleted'])}


def outcome(label, got):
    """Outcome of one strategy answer `got` (a v2 member or None) against the case's truth label."""
    if label.kind == 'matchable':
        return 'rejected' if got is None else ('correct' if got == label.v2_member else 'wrong')
    if label.kind == 'deleted':
        return 'deleted_rejected' if got is None else 'wrong_deleted'
    return label.kind  # changed / no_truth: excluded from every metric


def tally(c, label, out):
    c[label.kind] += 1  # matchable / deleted / changed / no_truth
    if out in ('correct', 'rejected', 'deleted_rejected'):
        c[out] += 1
    elif out == 'wrong':
        c['wrong'] += 1
    elif out == 'wrong_deleted':
        c['wrong'] += 1; c['wrong_deleted'] += 1


def _member(m):
    return None if m is None else f"{m['class']}->{m['descriptor']}"


def answers(old, v2_list, v2_by_member, keep, expected=None, *, siblings=(), v2_by_class=None, cache=None,
            v1_list=None):
    """The three strategies' answers for one v1 method: Dexora generic matcher, Morphe-style baseline, and
    `pinned` (the identical obfuscated member, as a hard-coded patch would use); plus Dexora's evidence."""
    mem = _member(old)
    got, ev = migrate.match_with_context(old, v2_list, siblings=siblings, keep=keep, new_by_class=v2_by_class,
                                         cache=cache, old_methods=v1_list)
    top = ev['candidates']
    side = lambda m: None if m is None else {'member': m, 'sims': _rounded(migrate.feature_sims(old, v2_by_member[m]))}
    evidence = {'candidates': ev['candidate_count'], 'best': side(top[0]['member'] if top else None),
                'second': side(top[1]['member'] if len(top) > 1 else None),
                'truth': side(expected if expected in v2_by_member else None), 'context': ev['context'], 'reverse': ev['reverse'], 'kept_name': ev['kept_name']}
    return {'dexora': _member(got), 'baseline': _member(baseline.match(old, v2_list, keep=keep)),
            'pinned': mem if mem in v2_by_member else None}, evidence


def _rounded(sims):
    return {k: None if v is None else round(v, 4) for k, v in sims.items()}


def evaluate_pair(app, v1, v2, split, cases, labels, v1_feats, v2_feats, keep=frozenset(), *, seed=None, ops=None,
                  originals=None):
    t0 = time.perf_counter()
    v2_list = [v2_feats[k] for k in sorted(v2_feats)]
    v1_list = [v1_feats[k] for k in sorted(v1_feats)]
    v1_by_class, v2_by_class, cache = {}, {}, {}
    for k in sorted(v1_feats):
        v1_by_class.setdefault(v1_feats[k]['class'], []).append(v1_feats[k])
    for m in v2_list:
        v2_by_class.setdefault(m['class'], []).append(m)
    c = {s: dict.fromkeys(COUNT_KEYS, 0) for s in STRATEGIES}
    rows = []
    for mem in cases:
        label = labels[mem]
        old = v1_feats.get(mem)
        sibs = [m for m in v1_by_class.get(old['class'], []) if m is not old] if old else []
        got, ev = answers(old, v2_list, v2_feats, keep, label.v2_member, siblings=sibs, v2_by_class=v2_by_class,
                          cache=cache, v1_list=v1_list) \
            if label.kind in ('matchable', 'deleted') else (dict.fromkeys(STRATEGIES), None)
        row = {'member': mem, 'original': (originals or {}).get(mem), 'label': label.kind, 'expected': label.v2_member,
               'op': (ops or {}).get(mem), 'evidence': ev}
        for s in STRATEGIES:
            out = outcome(label, got[s])
            tally(c[s], label, out)
            row[s] = {'answer': got[s], 'outcome': out}
        rows.append(row)
    return {'app': app, 'v1': v1, 'v2': v2, 'split': split, 'seed': seed, 'cases': rows, 'counts': c,
            'metrics': {s: metrics(c[s]) for s in STRATEGIES},
            'timing': {'seconds': round(time.perf_counter() - t0, 3)}}


def aggregate(pairs, split='evaluation'):
    """Sum counts over one split's pairs, then derive metrics. Gates read the default, evaluation pairs only:
    calibration pairs never count toward a gate (a calibration run aggregates its own pairs for tuning)."""
    ev = [p for p in pairs if p['split'] == split]
    out = {}
    for s in STRATEGIES:
        c = dict.fromkeys(COUNT_KEYS, 0)
        for p in ev:
            for k in COUNT_KEYS:
                c[k] += p['counts'][s][k]
        out[s] = {'counts': c, 'metrics': metrics(c)}
    return {'strategies': out, 'pairs': len(ev)}


def gates(agg, corpus):
    """Names of the failing hard gates (empty: PASS). A metric without evidence (null) fails closed.
    The repeat gate needs two reports and is `repeat_gate`."""
    fail = []
    apps = corpus.get('apps', [])
    if len(apps) < MIN_APPS or any(len(a.get('tags', [])) < MIN_TAGS for a in apps):
        fail.append('corpus_size')
    dx, bl = (agg['strategies'][s] for s in ('dexora', 'baseline'))
    dm, bm = dx['metrics'], bl['metrics']
    if dm['wrong_rate'] is None or dm['wrong_rate'] > MAX_WRONG_RATE:
        fail.append('dexora_wrong_rate')
    if dx['counts']['wrong_deleted'] > 0:
        fail.append('dexora_deleted_wrong')
    if dm['coverage'] is None or dm['coverage'] < MIN_COVERAGE:
        fail.append('dexora_coverage')
    if (None in (dm['coverage'], dm['wrong_rate']) or not (dm['coverage'] > (bm['coverage'] or 0))
            or not (bm['wrong_rate'] is None or dm['wrong_rate'] <= bm['wrong_rate'])):
        fail.append('versus_baseline')
    return fail


def canonical(rep):
    """The report without its `timing` sections, as sorted JSON: what two repeats must agree on byte for byte."""
    strip = lambda d: {k: v for k, v in d.items() if k != 'timing'}
    r = strip(rep)
    if isinstance(r.get('pairs'), list):
        r['pairs'] = [strip(p) for p in r['pairs']]
    return json.dumps(r, sort_keys=True, separators=(',', ':')).encode()


def repeat_gate(a, b):
    return [] if canonical(a) == canonical(b) else ['repeat']


def _exact(d, keys, where):
    if set(d) != set(keys):
        raise ValueError(f'{where}: keys {sorted(set(d) ^ set(keys))} missing or unexpected')


def validate(rep):
    _exact(rep, REPORT_KEYS, 'report')
    for p in rep['pairs']:
        _exact(p, PAIR_KEYS, 'pair')
        for x in (p['counts'], p['metrics']):
            _exact(x, STRATEGIES, 'pair strategies')
        for s in STRATEGIES:
            _exact(p['counts'][s], COUNT_KEYS, 'counts')
            _exact(p['metrics'][s], METRIC_KEYS, 'metrics')
        for case in p['cases']:
            _exact(case, CASE_KEYS, 'case')
    _exact(rep['aggregate'], ('strategies', 'pairs'), 'aggregate')
    _exact(rep['aggregate']['strategies'], STRATEGIES, 'aggregate strategies')
    for s in STRATEGIES:
        _exact(rep['aggregate']['strategies'][s], ('counts', 'metrics'), 'aggregate strategy')
        _exact(rep['aggregate']['strategies'][s]['counts'], COUNT_KEYS, 'aggregate counts')
        _exact(rep['aggregate']['strategies'][s]['metrics'], METRIC_KEYS, 'aggregate metrics')


def _pct(x):
    return 'n/a' if x is None else f'{100 * x:.2f}%'


def render_markdown(rep):
    a = rep['aggregate']
    out = [f"# Dexora P7 benchmark ({rep['kind']})", '',
           f"Verdict: **{rep['verdict']}**" + (f" (failing gates: {', '.join(rep['gates'])})" if rep['gates'] else ''),
           '', f"{'Calibration' if rep['verdict'] == 'CALIBRATION' else 'Evaluation'} pairs: {a['pairs']}", '',
           '| strategy | correct | wrong | rejected | deleted rejected | precision | coverage | wrong-rate |',
           '|---|---|---|---|---|---|---|---|']
    for s in STRATEGIES:
        c, m = a['strategies'][s]['counts'], a['strategies'][s]['metrics']
        out.append(f"| {s} | {c['correct']} | {c['wrong']} | {c['rejected']} | {c['deleted_rejected']}/{c['deleted']}"
                   f" | {_pct(m['precision'])} | {_pct(m['coverage'])} | {_pct(m['wrong_rate'])} |")
    out += ['', '| app | pair | split | Dexora coverage | Dexora wrong | baseline coverage |', '|---|---|---|---|---|---|']
    for p in rep['pairs']:
        out.append(f"| {p['app']} | {p['v1']} → {p['v2']} | {p['split']} | {_pct(p['metrics']['dexora']['coverage'])}"
                   f" | {p['counts']['dexora']['wrong']} | {_pct(p['metrics']['baseline']['coverage'])} |")
    return '\n'.join(out) + '\n'
