"""P5 migration benchmark tests on the synthetic v1/v2 decoded trees (real trees run in CI)."""
import json
import tempfile
import unittest
from pathlib import Path

from dexora import core, index, migrate, pipeline, transform

ROOT = Path(__file__).resolve().parents[1]
V1 = ROOT / 'tests/data/synthetic-decoded'
V2 = ROOT / 'tests/data/synthetic-decoded-v2'
REAL = [(ROOT / 'tests/data/fixture-decoded', ROOT / 'tests/data/fixture-v2-decoded')]
TRUTH = json.loads((ROOT / 'fixture-v2/MIGRATION-TRUTH.json').read_text())['methods']
SPECS = [ROOT / 'specs/p0-fixture.json', *sorted((ROOT / 'specs/regression').glob('*.json')),
         *sorted((ROOT / 'specs/benchmark').glob('*.json'))]
FLAG_V2 = 'Lcom/dexora/fixture/MainActivity;->largeModeEnabled()Z'


class MigrationTests(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.tmp = Path(t.name)

    def dbs(self, old=V1, new=V2):
        a, b = self.tmp / 'a.db', self.tmp / 'b.db'
        index.build(old, a); index.build(new, b)
        return a, b

    def check_benchmark(self, old, new):
        r = migrate.benchmark(migrate.load_specs(SPECS), old, new, TRUTH)
        s = r['summary']
        self.assertEqual({k: v['wrong'] for k, v in s.items()}, {'pinned': 0, 'selector': 0, 'fingerprint': 0})
        self.assertEqual(s['fingerprint']['coverage'], 1.0)
        self.assertLess(s['selector']['coverage'], 1.0)   # weak v1 selectors break on v2
        self.assertLess(s['pinned']['coverage'], s['selector']['coverage'])
        self.assertTrue(all(v['status'] == 'APPLIED' for v in r['migrated_specs'].values()))
        for c in r['cases']:
            if c['truth'] == FLAG_V2:
                self.assertEqual(c['pinned'], 'rejected')
                top, second = c['fingerprint_candidates'][:2]
                self.assertEqual(top['member'], FLAG_V2)
                self.assertGreaterEqual(top['score'] - second['score'], migrate.MIN_MARGIN)
        return r

    def test_benchmark_synthetic(self):
        r = self.check_benchmark(V1, V2)
        self.assertEqual(len(r['cases']), 7)
        self.assertEqual(r, migrate.benchmark(migrate.load_specs(SPECS), V1, V2, TRUTH))  # deterministic

    def test_benchmark_real_trees_when_present(self):
        for old, new in REAL:
            if not new.exists():
                self.skipTest('real v2 decoded tree not captured yet')
            self.check_benchmark(old, new)

    def test_migrated_weak_spec_hits_flag_not_decoy(self):
        a, b = self.dbs()
        spec = transform.load(ROOT / 'specs/benchmark/weak-shape.json')
        migrated, notes = migrate.migrate_spec(spec, a, b)
        self.assertEqual(notes[0]['to'], FLAG_V2)
        out = transform.run(migrated, V2, self.tmp / 'run')
        smali = (out['tree'] / 'smali/com/dexora/fixture/MainActivity.smali').read_text()
        self.assertIn('const/4 v0, 0x1', transform._method_block(smali, 'largeModeEnabled()Z').group(1))
        self.assertIn('const/4 v0, 0x0', transform._method_block(smali, 'betaBannerEnabled()Z').group(1))
        # The unmigrated weak spec is ambiguous on v2 and fails closed.
        with self.assertRaises(core.Rejected):
            transform.run(spec, V2, self.tmp / 'weak')

    def test_semantic_selector_is_kept(self):
        a, b = self.dbs()
        _, notes = migrate.migrate_spec(transform.load(ROOT / 'specs/p0-fixture.json'), a, b)
        self.assertEqual(notes[0]['selector'], 'kept')

    def test_ambiguity_fails_closed(self):
        # Make the decoy indistinguishable by giving it the flag's call-site context.
        tree = self.tmp / 'ambiguous'
        import shutil
        shutil.copytree(V2, tree)
        p = tree / 'smali/com/dexora/fixture/MainActivity.smali'
        p.write_text(p.read_text().replace('"BETA: ON"', '"MODE: LARGE"').replace('"BETA: OFF"', '"MODE: DEFAULT # not a comment"'))
        a, b = self.dbs(V1, tree)
        with self.assertRaisesRegex(core.Rejected, 'No confident match'):
            migrate.migrate_spec(transform.load(ROOT / 'specs/benchmark/weak-shape.json'), a, b)
        r = migrate.benchmark(migrate.load_specs(SPECS), V1, tree, TRUTH)
        self.assertEqual(sum(v['wrong'] for v in r['summary'].values()), 0)

    def test_v2_ui_expectation_includes_untouched_decoy(self):
        e = dict(pipeline.ui_expect(transform.load(ROOT / 'specs/p0-fixture.json')), extra=['BETA: OFF'])
        node = '<node text="{}" package="com.dexora.fixture" content-desc="{}"/>'
        good = ''.join([node.format('Dexora Verified', ''), node.format('MODE: LARGE', 'DEXORA_TEXT_SIZE_PX=63.0'),
                        node.format('UNCHANGED: READY', ''), node.format('BETA: OFF', '')])
        pipeline.verify_ui('<h>' + good + '</h>', e, 420, 1.0)
        with self.assertRaises(core.Rejected):
            pipeline.verify_ui('<h>' + good.replace('BETA: OFF', 'BETA: ON') + '</h>', e, 420, 1.0)


if __name__ == '__main__':
    unittest.main()
