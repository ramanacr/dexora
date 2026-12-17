"""P4 regression matrix: every regression spec applies cleanly and only where intended; every
rejected spec fails closed without writing; UI expectations derive from specs."""
import json
import shutil
import tempfile
import unittest
from pathlib import Path

from dexora import core, index, pipeline, transform

ROOT = Path(__file__).resolve().parents[1]
TREES = [p for p in (ROOT / 'tests/data/synthetic-decoded', ROOT / 'tests/data/fixture-decoded') if p.exists()]
REGRESSION = sorted((ROOT / 'specs/regression').glob('*.json'))
REJECTED = sorted((ROOT / 'specs/rejected').glob('*.json'))
SMALI = 'smali/com/dexora/fixture/MainActivity.smali'


def ui_xml(label, mode, px, marker, pkg=core.PACKAGE):
    node = '<node text="{}" package="{}" content-desc="{}"/>'
    return ('<hierarchy>' + node.format(label, pkg, '') + node.format(mode, pkg, f'DEXORA_TEXT_SIZE_PX={px}')
            + node.format(marker, pkg, '') + '</hierarchy>')


class RegressionMatrixTests(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.tmp = Path(t.name)
        self.n = 0

    def work(self):
        self.n += 1
        return self.tmp / f'w{self.n}'

    def test_matrix_covers_every_operation_kind(self):
        self.assertGreaterEqual(len(REGRESSION), 4)
        kinds = {op['op'] for p in REGRESSION for op in transform.load(p)['operations']}
        self.assertEqual(kinds, transform.OPS)
        self.assertGreaterEqual(len(REJECTED), 5)

    def test_regression_specs_apply_and_touch_only_targets(self):
        for tree in TREES:
            original = core.content_snapshot(tree)
            for path in REGRESSION:
                with self.subTest(tree=tree.name, spec=path.stem):
                    spec = transform.load(path)
                    w = self.work(); w.mkdir()
                    out = transform.run(spec, tree, w)
                    expect = pipeline.ui_expect(spec)
                    after = core.content_snapshot(out['tree'])
                    changed = {k for k in set(original) | set(after) if original.get(k) != after.get(k)}
                    self.assertEqual(changed, {r['file'] for r in out['resolved']})
                    smali = (out['tree'] / SMALI).read_text()
                    flag = transform._method_block(smali, 'useLargeText()Z').group(1)
                    self.assertIn(f'const/4 v0, 0x{int(expect["large"])}', flag)
                    self.assertIn(f'"{expect["marker"]}"', smali)
                    self.assertIn(f'>{expect["label"]}<', (out['tree'] / 'res/values/strings.xml').read_text())
                    self.assertEqual(core.manifest(out['tree']), core.manifest(tree))
            self.assertEqual(core.content_snapshot(tree), original)

    def test_rejected_specs_fail_closed_without_writes(self):
        for tree in TREES:
            for path in REJECTED:
                with self.subTest(tree=tree.name, spec=path.stem):
                    copy = self.work()
                    shutil.copytree(tree, copy)
                    before = core.content_snapshot(copy)
                    db = self.tmp / f'{self.n}.db'
                    index.build(copy, db)
                    with self.assertRaises(core.Rejected):
                        transform.apply(transform.validate(json.loads(path.read_text())), copy, db)
                    self.assertEqual(core.content_snapshot(copy), before)

    def test_rebuild_equivalence_allows_only_reencoded_rewritten_xml(self):
        spec = transform.load(ROOT / 'specs/regression/combined.json')
        w = self.work(); w.mkdir()
        out = transform.run(spec, TREES[0], w)
        applied = w / 'applied.db'; index.build(out['tree'], applied)

        def variant(edit):
            tree = self.work(); shutil.copytree(out['tree'], tree)
            edit(tree)
            db = self.tmp / f'{self.n}.db'; index.build(tree, db)
            return db

        strings = 'res/values/strings.xml'
        reencoded = variant(lambda t: (t / strings).write_text(
            (t / strings).read_text().replace("<?xml version='1.0' encoding='utf-8'?>", '<?xml version="1.0" encoding="utf-8"?>') + '\n'))
        self.assertEqual(pipeline.rebuild_equivalent(spec, out['resolved'], applied, reencoded), [strings])
        self.assertEqual(pipeline.rebuild_equivalent(spec, out['resolved'], applied, applied), [])
        smali = variant(lambda t: (t / SMALI).write_text((t / SMALI).read_text().replace('UNCHANGED: ALL', 'UNCHANGED: ODD')))
        public = variant(lambda t: (t / 'res/values/public.xml').write_text((t / 'res/values/public.xml').read_text() + '\n'))
        for db in (smali, public):
            with self.assertRaises(core.Rejected):
                pipeline.rebuild_equivalent(spec, out['resolved'], applied, db)

    def test_ui_expectations(self):
        p0 = transform.load(ROOT / 'specs/p0-fixture.json')
        self.assertEqual(pipeline.ui_expect(), {'label': 'Dexora Fixture', 'large': False, 'marker': 'UNCHANGED: READY'})
        self.assertEqual(pipeline.ui_expect(p0), {'label': 'Dexora Verified', 'large': True, 'marker': 'UNCHANGED: READY'})
        odd = {'operations': [{'op': 'replace_string_literal', 'expect': 'MODE: LARGE', 'value': 'MODE: HUGE'}]}
        with self.assertRaises(core.Rejected):
            pipeline.ui_expect(odd)

    def test_verify_ui_uses_spec_expectations(self):
        e = pipeline.ui_expect(transform.load(ROOT / 'specs/regression/combined.json'))
        ok = pipeline.verify_ui(ui_xml('Dexora Combined', 'MODE: LARGE', 63.0, 'UNCHANGED: ALL'), e, 420, 1.0)
        self.assertEqual(ok['expected_px'], 63.0)
        bad = [ui_xml('Dexora Fixture', 'MODE: LARGE', 63.0, 'UNCHANGED: ALL'),
               ui_xml('Dexora Combined', 'MODE: LARGE', 36.75, 'UNCHANGED: ALL'),
               ui_xml('Dexora Combined', 'MODE: LARGE', 63.0, 'UNCHANGED: READY'),
               ui_xml('Dexora Combined', 'MODE: DEFAULT', 63.0, 'UNCHANGED: ALL')]
        for xml in bad:
            with self.subTest(xml=xml[:60]), self.assertRaises(core.Rejected):
                pipeline.verify_ui(xml, e, 420, 1.0)
        with self.assertRaises(core.Rejected):
            pipeline.verify_ui(ui_xml('Dexora Combined', 'MODE: LARGE', 63.0, 'UNCHANGED: ALL'), e, 420, 1.3)


if __name__ == '__main__':
    unittest.main()
