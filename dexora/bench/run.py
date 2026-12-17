"""P7 benchmark runner. `synthetic` (P7-A): build the synthetic set and seeded mutation variants with R8, index
them DEX-only, score every mutation case with Dexora, the Morphe-style baseline and `pinned`, and gate.
`evaluate` (P7-B): the same scoring over cached real-app builds (see `corpus`); `compare` applies the repeat
and hard gates to two evaluation reports.

    python -m dexora.bench.run synthetic --sdk "$ANDROID_HOME" --baksmali DIR_OR_JAR --out out-synth
    python -m dexora.bench.run evaluate --corpus bench/corpus.json --cache bench-corpus --baksmali DIR --out OUT
    python -m dexora.bench.run compare A/bench-report.json B/bench-report.json --corpus bench/corpus.json
"""
from pathlib import Path
import argparse, json, random, shutil, sqlite3, sys, time

from .. import index, migrate
from . import corpus as corpus_mod, mapping, mutate, r8, report, sample, source, truth
from .truth import Label

ROOT = Path(__file__).resolve().parents[2]
SYNTH_SRC = ROOT / 'fixture-synth' / 'src'
SYNTH_RULES = ROOT / 'fixture-synth' / 'proguard-rules.pro'
BUILD_TOOLS, PLATFORM = '35.0.0', 'android-35'
CORPUS_SEED = 1729
CORPUS_LIMITS = dict(max_files=200_000, max_file_bytes=64 * 1024 * 1024)  # real apps: many large smali files


def _peak_kb():
    try:
        import resource
        return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    except (ImportError, AttributeError):
        return None


def schedule(seed, variants, per=3):
    """Operators per variant: cycles of all operators in seed-shuffled order, so every operator is scheduled."""
    rng = random.Random(seed)
    seq = []
    while len(seq) < variants * per:
        p = list(mutate.OPERATORS); rng.shuffle(p); seq += p
    return [tuple(seq[i * per:(i + 1) * per]) for i in range(variants)]


def build_and_index(src, out, *, sdk, baksmali_jar, builder=r8.build, disassembler=r8.baksmali, rules=SYNTH_RULES):
    """R8-build `src`, disassemble DEX-only, index; returns (mapping, {member: features})."""
    sdk = Path(sdk)
    o = builder(src, Path(out) / 'build', android_jar=sdk / 'platforms' / PLATFORM / 'android.jar',
                d8_jar=sdk / 'build-tools' / BUILD_TOOLS / 'lib' / 'd8.jar', rules=rules)
    smali = disassembler(o.dex_dir, Path(out) / 'smali', jar=baksmali_jar)
    db = Path(out) / 'index.db'
    db.unlink(missing_ok=True)
    index.build_dex(smali, db)
    con = sqlite3.connect(db)
    try:
        _, by_member = migrate.features(con)
    finally:
        con.close()
    return mapping.parse(o.mapping.read_text(encoding='utf-8')), by_member


def originals(mp):
    """{obfuscated member: 'orig.Class.name(desc)'} for the methods a mapping keeps (inline frames excluded)."""
    return {mapping.obf_member(mp, x): f'{x.orig_class}.{x.orig_name}{x.orig_desc}' for x in mp.methods
            if not x.inlined}


def synthetic_gates(cases, agg):
    """P7-A gate: Dexora gives 0 wrong answers, and every operator yields at least one scored case."""
    fail = ['synthetic_wrong'] if agg['strategies']['dexora']['counts']['wrong'] else []
    scored = {c['op'] for c in cases if c['label'] in ('matchable', 'deleted')}
    return fail + [f'operator_missing:{op}' for op in mutate.OPERATORS if op not in scored]


def write_report(rep, out, stem):
    report.validate(rep)
    out = Path(out); out.mkdir(parents=True, exist_ok=True)
    (out / f'{stem}.json').write_text(json.dumps(rep, indent=1, sort_keys=True) + '\n', encoding='utf-8')
    (out / f'{stem}.md').write_text(report.render_markdown(rep), encoding='utf-8')


def synthetic(*, sdk, baksmali_jar, out, seed=7, variants=24, builder=r8.build, disassembler=r8.baksmali,
              src=SYNTH_SRC):
    t0, out = time.perf_counter(), Path(out)
    kw = dict(sdk=sdk, baksmali_jar=baksmali_jar, builder=builder, disassembler=disassembler)
    m0, f0 = build_and_index(src, out / 'v0', **kw)
    pairs = []
    for i, ops in enumerate(schedule(seed, variants)):
        name, vseed = f'variant-{i:02d}', seed * 1000 + i
        log = mutate.generate(src, out / name / 'src', seed=vseed, ops=len(ops), only=ops)
        mi, fi = build_and_index(out / name / 'src', out / name, **kw)
        labels, op_of = {}, {}
        for mu in log:
            for k, lab in mutate.truth([mu], m0, mi).items():
                # The mapping and the disassembled DEX must agree; a member missing from either is not scored.
                if k not in f0 or (lab.kind == 'matchable' and lab.v2_member not in fi):
                    lab = Label('no_truth')
                labels[k], op_of[k] = lab, mu.op
        pairs.append(report.evaluate_pair('synthetic', 'v0', name, 'evaluation', sorted(labels), labels, f0, fi,
                                          seed=vseed, ops=op_of, originals=originals(m0)))
    agg = report.aggregate(pairs)
    gates = synthetic_gates([c for p in pairs for c in p['cases']], agg)
    rep = {'schema': report.SCHEMA_VERSION, 'kind': 'synthetic', 'pairs': pairs, 'aggregate': agg, 'gates': gates,
           'verdict': 'NO-GO' if gates else 'GO',
           'timing': {'seconds': round(time.perf_counter() - t0, 1), 'peak_rss_kb': _peak_kb()}}
    write_report(rep, out, 'synthetic-report')
    return rep


def load_version(cdir, work, *, baksmali_jar, disassembler=r8.baksmali):
    """One cached build: verify every file against its manifest (fail closed), disassemble the DEX, index it
    DEX-only, and return (mapping, {member: features}, declared source methods)."""
    corpus_mod.verify(cdir)
    work = Path(work)
    if work.exists():
        shutil.rmtree(work)
    smali = disassembler(Path(cdir) / 'dex', work / 'smali', jar=baksmali_jar)
    db = work / 'index.db'
    index.build_dex(smali, db, **CORPUS_LIMITS)
    con = sqlite3.connect(db)
    try:
        _, by_member = migrate.features(con)
    finally:
        con.close()
    shutil.rmtree(smali)
    return (mapping.parse((Path(cdir) / 'mapping.txt').read_text(encoding='utf-8')), by_member,
            source.read(Path(cdir) / 'source-methods.json'))


def _selected(corpus, split):
    return [p for p in corpus_mod.pairs(corpus) if split == 'all' or p['split'] == split]


def evaluate(corpus, cache_dir, baksmali_jar, out, *, split='all', pair=None, disassembler=r8.baksmali,
             seed=CORPUS_SEED):
    """Score every (selected) corpus pair; `split='calibration'` is the tuning run and gates nothing.
    `pair=(app, v1)` scores that one pair only (a CI matrix cell): its report is input to `assemble`."""
    t0, out, cache_dir = time.perf_counter(), Path(out), Path(cache_dir)
    todo = [p for p in _selected(corpus, split) if pair is None or (p['app'], p['v1']) == tuple(pair)]
    if pair is not None and len(todo) != 1:
        raise ValueError(f'no corpus pair {pair} in split {split}')
    for p in todo:  # every input is checked before any work, so a tampered cache fails the whole run
        for sha in (p['sha1'], p['sha2']):
            corpus_mod.verify(cache_dir / p['app'] / sha)
    loaded, pairs = {}, []
    for p in todo:
        for sha in (p['sha1'], p['sha2']):
            if (p['app'], sha) not in loaded:
                loaded = {k: v for k, v in loaded.items() if k[0] == p['app'] and k[1] in (p['sha1'], p['sha2'])}
                loaded[(p['app'], sha)] = load_version(cache_dir / p['app'] / sha, out / 'work' / p['app'] / sha,
                                                       baksmali_jar=baksmali_jar, disassembler=disassembler)
        (m1, f1, src1), (m2, f2, src2) = loaded[(p['app'], p['sha1'])], loaded[(p['app'], p['sha2'])]
        labels = {}
        for k, lab in truth.label_pair(m1, m2, src2, src1).items():
            # The mapping and the disassembled DEX must agree; a member missing from either is not scored.
            if k not in f1 or (lab.kind == 'matchable' and lab.v2_member not in f2):
                lab = truth.Label('no_truth')
            labels[k] = lab
        cases = sample.stratified(labels, f1, seed=seed)
        pairs.append(report.evaluate_pair(p['app'], p['v1'], p['v2'], p['split'], cases, labels, f1, f2, seed=seed,
                                          originals=originals(m1)))
    shutil.rmtree(out / 'work', ignore_errors=True)
    return _finish(pairs, corpus, 'pair' if pair is not None else split, t0, out)


def _finish(pairs, corpus, split, t0, out):
    if split == 'pair':
        agg, gates, verdict = report.aggregate(pairs, pairs[0]['split']), [], 'PAIR'
    elif split == 'calibration':
        agg, gates, verdict = report.aggregate(pairs, 'calibration'), [], 'CALIBRATION'
    else:
        agg = report.aggregate(pairs)
        gates = report.gates(agg, corpus)
        verdict = 'NO-GO' if gates else 'GO'
    rep = {'schema': report.SCHEMA_VERSION, 'kind': 'corpus', 'pairs': pairs, 'aggregate': agg, 'gates': gates,
           'verdict': verdict, 'timing': {'seconds': round(time.perf_counter() - t0, 1), 'peak_rss_kb': _peak_kb()}}
    write_report(rep, out, 'bench-report')
    return rep


def assemble(paths, corpus, out, *, split='all'):
    """Merge per-pair reports (CI matrix cells) into one report, in corpus order, and gate it. Every selected
    pair must appear exactly once; anything else fails closed."""
    t0, got = time.perf_counter(), {}
    for path in paths:
        r = json.loads(Path(path).read_text(encoding='utf-8'))
        report.validate(r)
        for p in r['pairs']:
            k = (p['app'], p['v1'], p['v2'], p['split'])
            if k in got:
                raise ValueError(f'pair {k} reported twice')
            got[k] = p
    want = [(p['app'], p['v1'], p['v2'], p['split']) for p in _selected(corpus, split)]
    if sorted(got) != sorted(want):
        raise ValueError(f'pair reports do not match the corpus: missing {sorted(set(want) - set(got))}, '
                         f'unexpected {sorted(set(got) - set(want))}')
    return _finish([got[k] for k in want], corpus, split, t0, Path(out))


def compare(a, b, corpus=None):
    """Failing gates over two evaluation repeats: `repeat` unless identical apart from timing, plus the hard
    gates of the first (recomputed from its aggregate when the corpus is given). Empty: PASS."""
    ra, rb = (json.loads(Path(x).read_text(encoding='utf-8')) for x in (a, b))
    hard = report.gates(ra['aggregate'], corpus) if corpus is not None else list(ra['gates'])
    return report.repeat_gate(ra, rb) + hard


def main(argv=None):
    ap = argparse.ArgumentParser(prog='python -m dexora.bench.run', description='Dexora P7 benchmark')
    sub = ap.add_subparsers(dest='cmd', required=True)
    s = sub.add_parser('synthetic', help='P7-A synthetic mutation suite')
    s.add_argument('--sdk', type=Path, required=True)
    s.add_argument('--baksmali', type=Path, required=True, help='fat baksmali jar, or a directory of its jars')
    s.add_argument('--out', type=Path, required=True)
    s.add_argument('--seed', type=int, default=7)
    s.add_argument('--variants', type=int, default=24)
    e = sub.add_parser('evaluate', help='P7-B real corpus (cached builds)')
    e.add_argument('--corpus', type=Path, required=True)
    e.add_argument('--cache', type=Path, required=True, help='directory of <app>/<sha>/ cached builds')
    e.add_argument('--baksmali', type=Path, required=True)
    e.add_argument('--out', type=Path, required=True)
    e.add_argument('--split', choices=('all', 'calibration', 'evaluation'), default='all')
    e.add_argument('--pair', nargs=2, metavar=('APP', 'V1'), help='score one pair (CI matrix cell)')
    m = sub.add_parser('assemble', help='P7-B merge per-pair reports and gate')
    m.add_argument('reports', type=Path, nargs='+')
    m.add_argument('--corpus', type=Path, required=True)
    m.add_argument('--out', type=Path, required=True)
    m.add_argument('--split', choices=('all', 'calibration', 'evaluation'), default='all')
    c = sub.add_parser('compare', help='P7-B repeat and hard gates over two evaluation reports')
    c.add_argument('a', type=Path)
    c.add_argument('b', type=Path)
    c.add_argument('--corpus', type=Path, required=True)
    a = ap.parse_args(argv)
    if a.cmd == 'evaluate':
        rep = evaluate(corpus_mod.load(a.corpus), a.cache, a.baksmali, a.out, split=a.split, pair=a.pair)
        dx = rep['aggregate']['strategies']['dexora']
        print(f"P7-B {rep['verdict']}: dexora {dx['counts']} gates={rep['gates']}")
        return 0
    if a.cmd == 'assemble':
        rep = assemble(a.reports, corpus_mod.load(a.corpus), a.out, split=a.split)
        dx = rep['aggregate']['strategies']['dexora']
        print(f"P7-B {rep['verdict']}: dexora {dx['counts']} gates={rep['gates']}")
        return 0
    if a.cmd == 'compare':
        fails = compare(a.a, a.b, corpus_mod.load(a.corpus))
        print('P7-B ' + (f'NO-GO: {fails}' if fails else 'GO: repeats identical, every hard gate passes'))
        return 1 if fails else 0
    rep = synthetic(sdk=a.sdk, baksmali_jar=a.baksmali, out=a.out, seed=a.seed, variants=a.variants)
    dx = rep['aggregate']['strategies']['dexora']
    print(f"P7-A {rep['verdict']}: dexora {dx['counts']} gates={rep['gates']}")
    return 0 if rep['verdict'] == 'GO' else 1


if __name__ == '__main__':
    sys.exit(main())
