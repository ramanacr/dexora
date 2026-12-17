"""P7 benchmark runner. `synthetic` (P7-A): build the synthetic set and seeded mutation variants with R8, index
them DEX-only, score every mutation case with Dexora, the Morphe-style baseline and `pinned`, and gate.

    python -m dexora.bench.run synthetic --sdk "$ANDROID_HOME" --baksmali DIR_OR_JAR --out out-synth
"""
from pathlib import Path
import argparse, json, random, sqlite3, sys, time

from .. import index, migrate
from . import mapping, mutate, r8, report
from .truth import Label

ROOT = Path(__file__).resolve().parents[2]
SYNTH_SRC = ROOT / 'fixture-synth' / 'src'
SYNTH_RULES = ROOT / 'fixture-synth' / 'proguard-rules.pro'
BUILD_TOOLS, PLATFORM = '35.0.0', 'android-35'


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
                                          seed=vseed, ops=op_of))
    agg = report.aggregate(pairs)
    gates = synthetic_gates([c for p in pairs for c in p['cases']], agg)
    rep = {'schema': report.SCHEMA_VERSION, 'kind': 'synthetic', 'pairs': pairs, 'aggregate': agg, 'gates': gates,
           'verdict': 'NO-GO' if gates else 'GO',
           'timing': {'seconds': round(time.perf_counter() - t0, 1), 'peak_rss_kb': _peak_kb()}}
    write_report(rep, out, 'synthetic-report')
    return rep


def main(argv=None):
    ap = argparse.ArgumentParser(prog='python -m dexora.bench.run', description='Dexora P7 benchmark')
    sub = ap.add_subparsers(dest='cmd', required=True)
    s = sub.add_parser('synthetic', help='P7-A synthetic mutation suite')
    s.add_argument('--sdk', type=Path, required=True)
    s.add_argument('--baksmali', type=Path, required=True, help='fat baksmali jar, or a directory of its jars')
    s.add_argument('--out', type=Path, required=True)
    s.add_argument('--seed', type=int, default=7)
    s.add_argument('--variants', type=int, default=24)
    a = ap.parse_args(argv)
    rep = synthetic(sdk=a.sdk, baksmali_jar=a.baksmali, out=a.out, seed=a.seed, variants=a.variants)
    dx = rep['aggregate']['strategies']['dexora']
    print(f"P7-A {rep['verdict']}: dexora {dx['counts']} gates={rep['gates']}")
    return 0 if rep['verdict'] == 'GO' else 1


if __name__ == '__main__':
    sys.exit(main())
