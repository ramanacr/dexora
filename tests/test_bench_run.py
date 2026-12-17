import hashlib, json, shutil, tempfile, unittest
from pathlib import Path

from dexora.bench import mutate, report, run, tools

DATA = Path(__file__).parent / 'data'


class ToolsTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)
        self.src = self.tmp / 'x.jar'
        self.src.write_bytes(b'jar bytes')

    def manifest(self, digest):
        m = self.tmp / 'tools.json'
        m.write_text(json.dumps({'baksmali': {'version': '0', 'jars': [
            {'name': 'x.jar', 'url': self.src.as_uri(), 'sha256': digest}]}}))
        return m

    def test_fetch_verifies_sha256(self):
        good = hashlib.sha256(b'jar bytes').hexdigest()
        out = tools.fetch(self.manifest(good), self.tmp / 'dest', delay=0)
        self.assertEqual((out / 'x.jar').read_bytes(), b'jar bytes')

    def test_fetch_mismatch_fails_closed(self):
        with self.assertRaises(ValueError):
            tools.fetch(self.manifest('0' * 64), self.tmp / 'dest', delay=0)
        self.assertFalse((self.tmp / 'dest' / 'x.jar').exists())

    def test_repository_manifest_is_pinned(self):
        m = json.loads((Path(__file__).resolve().parents[1] / 'bench' / 'tools.json').read_text())
        jars = m['baksmali']['jars']
        self.assertEqual(m['baksmali']['version'], '3.0.9')
        self.assertTrue(all(len(j['sha256']) == 64 and j['url'].startswith('https://') for j in jars))
        self.assertIn('smali-baksmali-3.0.9.jar', {j['url'].rsplit('/', 1)[1] for j in jars})


class SyntheticWiringTests(unittest.TestCase):
    def test_run_synthetic_wiring(self):
        tmp = Path(tempfile.mkdtemp()); self.addCleanup(shutil.rmtree, tmp)
        built = []

        def fake_build(src, out, *, android_jar, d8_jar, rules, min_api=23):
            built.append(src)
            dex = Path(out) / 'dex'; dex.mkdir(parents=True, exist_ok=True)
            (dex / 'classes.dex').write_bytes(b'')
            (Path(out) / 'mapping.txt').write_text('com.ex.A -> a.a:\n')
            from dexora.bench.r8 import R8Output
            return R8Output(dex, Path(out) / 'mapping.txt')

        def fake_baksmali(dex_dir, out, *, jar):
            shutil.copytree(DATA / 'dex-smali' / 'ok', out)
            return Path(out)

        rep = run.synthetic(sdk=tmp / 'sdk', baksmali_jar=tmp / 'bak', out=tmp / 'out', variants=4,
                            builder=fake_build, disassembler=fake_baksmali)
        self.assertEqual(len(built), 5)
        report.validate(rep)
        self.assertEqual(rep['kind'], 'synthetic')
        self.assertEqual(len(rep['pairs']), 4)
        self.assertEqual(rep['verdict'], 'NO-GO')  # no case could be scored: operators missing, fail closed
        self.assertTrue(any(g.startswith('operator_missing:') for g in rep['gates']))
        saved = json.loads((tmp / 'out' / 'synthetic-report.json').read_text())
        self.assertEqual(report.canonical(saved), report.canonical(rep))
        self.assertTrue((tmp / 'out' / 'synthetic-report.md').is_file())

    def test_operator_schedule_covers_every_operator(self):
        plan = run.schedule(seed=7, variants=24, per=3)
        self.assertEqual(len(plan), 24)
        self.assertTrue(all(len(v) == 3 for v in plan))
        self.assertEqual({op for v in plan for op in v}, set(mutate.OPERATORS))
        self.assertEqual(plan, run.schedule(seed=7, variants=24, per=3))

    def test_synthetic_gates(self):
        def case(op, outcome):
            return {'member': 'm', 'label': 'matchable', 'expected': 'x', 'op': op,
                    **{s: {'answer': None, 'outcome': outcome} for s in report.STRATEGIES}}
        cases = [case(op, 'correct') for op in mutate.OPERATORS]
        agg = {'strategies': {s: {'counts': {'wrong': 0}} for s in report.STRATEGIES}}
        self.assertEqual(run.synthetic_gates(cases, agg), [])
        agg['strategies']['dexora']['counts']['wrong'] = 1
        self.assertEqual(run.synthetic_gates(cases[1:], agg), ['synthetic_wrong', f'operator_missing:{mutate.OPERATORS[0]}'])
        no_truth = [dict(cases[0], label='no_truth')] + cases[1:]
        agg['strategies']['dexora']['counts']['wrong'] = 0
        self.assertEqual(run.synthetic_gates(no_truth, agg), [f'operator_missing:{mutate.OPERATORS[0]}'])


if __name__ == '__main__':
    unittest.main()


class CorpusEvaluateTests(unittest.TestCase):
    """P7-B `evaluate` / `compare` wiring. Real builds run only in CI; here the cache dirs are made by
    `corpus.collect` from fake build trees and baksmali is replaced by a copy of an indexed smali fixture."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp()); self.addCleanup(shutil.rmtree, self.tmp)
        from dexora.bench import corpus
        self.corpus = {'apps': [{'id': f'a{i}', 'repo': f'https://github.com/x/a{i}', 'licence': 'MIT',
                                 'module': 'app', 'task': ':app:minifyReleaseWithR8', 'jdk': '21',
                                 'tags': [{'tag': f'v{j}', 'sha': f'{i}{j}'.rjust(40, '0'), 'wrapper_sha256': 'f' * 64}
                                          for j in range(3)]} for i in range(5)]}
        self.cache = self.tmp / 'cache'
        for a in self.corpus['apps']:
            for t in a['tags']:
                repo = self.tmp / 'repos' / a['id'] / t['tag']
                (repo / 'app/src/main/java/com/ex').mkdir(parents=True)
                (repo / 'app/src/main/java/com/ex/A.java').write_text('package com.ex; class A { void m() {} }')
                m = repo / 'app/build/outputs/mapping/release/mapping.txt'
                m.parent.mkdir(parents=True); m.write_text('com.ex.A -> a.a:\n')
                d = repo / 'app/build/intermediates/dex/release/minifyReleaseWithR8'
                d.mkdir(parents=True); (d / 'classes.dex').write_bytes(t['sha'].encode())
                corpus.collect(repo, 'app', self.cache / a['id'] / t['sha'], app_id=a['id'], tag=t['tag'], sha=t['sha'])
        self.disassembled = []

    def fake_baksmali(self, dex_dir, out, *, jar):
        self.disassembled.append(Path(dex_dir))
        shutil.copytree(DATA / 'dex-smali' / 'ok', out)
        return Path(out)

    def evaluate(self, out, split='all'):
        return run.evaluate(self.corpus, self.cache, self.tmp / 'bak', self.tmp / out, split=split,
                            disassembler=self.fake_baksmali)

    def test_evaluate_splits_and_writes_reports(self):
        rep = self.evaluate('all')
        report.validate(rep)
        self.assertEqual(rep['kind'], 'corpus')
        self.assertEqual([p['split'] for p in rep['pairs'] if p['app'] == 'a0'], ['calibration', 'evaluation'])
        self.assertTrue((self.tmp / 'all' / 'bench-report.json').is_file())
        self.assertEqual(rep['verdict'], 'NO-GO')  # nothing scored: every metric is null and fails closed
        cal = self.evaluate('cal', split='calibration')
        self.assertEqual({p['split'] for p in cal['pairs']}, {'calibration'})
        self.assertEqual((cal['verdict'], cal['gates']), ('CALIBRATION', []))

    def test_evaluate_rejects_tampered_dex(self):
        (self.cache / 'a2' / self.corpus['apps'][2]['tags'][1]['sha'] / 'dex' / 'classes.dex').write_bytes(b'evil')
        with self.assertRaises(ValueError):
            self.evaluate('t')

    def test_compare_ignores_runtime_only(self):
        rep = self.evaluate('r1')
        rep['gates'], rep['verdict'] = [], 'GO'
        a, b = self.tmp / 'a.json', self.tmp / 'b.json'
        a.write_text(json.dumps(rep))
        rep['timing']['seconds'] += 99; rep['pairs'][0]['timing']['seconds'] += 5
        b.write_text(json.dumps(rep))
        self.assertEqual(run.compare(a, b), [])
        rep['pairs'][0]['cases'] = rep['pairs'][0]['cases'] + [{'member': 'x'}]
        b.write_text(json.dumps(rep))
        self.assertEqual(run.compare(a, b), ['repeat'])

    def test_compare_fails_on_gate(self):
        rep = self.evaluate('r2')
        a = self.tmp / 'a.json'; a.write_text(json.dumps(rep))
        fails = run.compare(a, a)
        self.assertIn('dexora_coverage', fails)
        self.assertNotIn('repeat', fails)

    def test_assemble_per_pair_reports_equals_whole_run(self):
        whole = self.evaluate('whole')
        parts = []
        for p in __import__('dexora.bench.corpus', fromlist=['pairs']).pairs(self.corpus):
            rep = run.evaluate(self.corpus, self.cache, self.tmp / 'bak', self.tmp / 'pp' / p['app'] / p['v1'],
                               pair=(p['app'], p['v1']), disassembler=self.fake_baksmali)
            self.assertEqual(len(rep['pairs']), 1)
            parts.append(self.tmp / 'pp' / p['app'] / p['v1'] / 'bench-report.json')
        merged = run.assemble(list(reversed(parts)), self.corpus, self.tmp / 'merged')
        self.assertEqual(report.canonical(merged), report.canonical(whole))
        with self.assertRaises(ValueError):
            run.assemble(parts[:-1], self.corpus, self.tmp / 'short')  # a missing pair fails closed
