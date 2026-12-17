"""P2 transformation tests on the synthetic decoded tree (real tree exercised by CI pipeline)."""
import copy
import json
import shutil
import tempfile
import unittest
from pathlib import Path

from dexora import core, index, transform

ROOT = Path(__file__).resolve().parents[1]
SYNTHETIC = ROOT / 'tests/data/synthetic-decoded'
REAL = ROOT / 'tests/data/fixture-decoded'
P0_SPEC = json.loads((ROOT / 'specs/p0-fixture.json').read_text())
CLS = 'Lcom/dexora/fixture/MainActivity;'


class TransformTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.tmp = Path(self.temp.name)
        self.n = 0

    def work(self):
        self.n += 1
        d = self.tmp / f'w{self.n}'
        d.mkdir()
        return d

    def test_p0_spec_resolves_semantically_and_applies(self):
        out = transform.run(P0_SPEC, SYNTHETIC, self.work())
        self.assertEqual(out['resolved'][1]['class'], CLS)
        self.assertEqual(out['resolved'][1]['descriptor'], 'useLargeText()Z')
        self.assertEqual(out['changed_tables'], ['app', 'files', 'instructions', 'meta', 'methods', 'resources'])
        smali = (out['tree'] / 'smali/com/dexora/fixture/MainActivity.smali').read_text()
        self.assertIn('const/4 v0, 0x1', smali)
        # The P0 core verifier accepts the P2 result: same edit as the hand-coded P0 patch.
        core.verify(out['tree'], core.manifest(SYNTHETIC), True)

    def test_matches_p0_core_patch_byte_for_byte_on_smali(self):
        a = self.tmp / 'core'; shutil.copytree(SYNTHETIC, a); core.apply(a)
        out = transform.run(P0_SPEC, SYNTHETIC, self.work())
        rel = 'smali/com/dexora/fixture/MainActivity.smali'
        self.assertEqual((a / rel).read_text(), (out['tree'] / rel).read_text())
        self.assertEqual(core.content_snapshot(a), core.content_snapshot(out['tree']))

    def test_replace_string_literal(self):
        spec = {'spec_version': 1, 'package': 'com.dexora.fixture', 'operations': [
            {'op': 'replace_string_literal', 'target': {'uses_string': 'MODE: LARGE'}, 'expect': 'MODE: LARGE', 'value': 'MODE: HUGE'}]}
        out = transform.run(spec, SYNTHETIC, self.work())
        con = index.connect(out['tree'].parent / 'after.db')
        self.addCleanup(con.close)
        self.assertEqual(index.string_usages(con, 'MODE: HUGE'), [(CLS, 'onCreate(Landroid/os/Bundle;)V')])
        self.assertEqual(index.string_usages(con, 'MODE: LARGE'), [])
        self.assertEqual(out['changed_tables'], ['files', 'instructions', 'meta', 'methods', 'refs'])

    def test_preconditions_fail_closed_without_writing(self):
        cases = {
            'wrong-expect-resource': {'op': 'set_string_resource', 'name': 'app_name', 'expect': 'Other', 'value': 'X'},
            'missing-resource': {'op': 'set_string_resource', 'name': 'nope', 'expect': 'a', 'value': 'b'},
            'ambiguous-selector': {'op': 'set_boolean_return', 'target': {'class': CLS}, 'expect': False, 'value': True},
            'no-match': {'op': 'set_boolean_return', 'target': {'returns': 'Z', 'shape': 'const/4 0x1|return'}, 'expect': True, 'value': False},
            'wrong-bool-expect': {'op': 'set_boolean_return', 'target': {'descriptor': 'useLargeText()Z'}, 'expect': True, 'value': False},
            'literal-count': {'op': 'replace_string_literal', 'target': {'uses_string': 'MODE: LARGE'}, 'expect': 'MODE: LARGE', 'value': 'X', 'count': 2},
        }
        for name, op in cases.items():
            with self.subTest(name):
                tree = self.tmp / name; shutil.copytree(SYNTHETIC, tree)
                db = self.tmp / f'{name}.db'; index.build(tree, db)
                before = core.content_snapshot(tree)
                spec = {'spec_version': 1, 'package': 'com.dexora.fixture',
                        'operations': [P0_SPEC['operations'][0], op] if name != 'wrong-expect-resource' else [op]}
                with self.assertRaises(core.Rejected):
                    transform.apply(spec, tree, db)
                self.assertEqual(core.content_snapshot(tree), before)

    def test_spec_validation(self):
        bad = {
            'version': {**P0_SPEC, 'spec_version': 2},
            'package': {**P0_SPEC, 'package': 'com.other'},
            'extra-key': {**P0_SPEC, 'script': 'rm -rf'},
            'unknown-op': {**P0_SPEC, 'operations': [{'op': 'add_permission', 'name': 'x'}]},
            'unsafe-text': {**P0_SPEC, 'operations': [{'op': 'set_string_resource', 'name': 'app_name', 'expect': 'Dexora Fixture', 'value': 'a"b'}]},
            'unknown-selector': {**P0_SPEC, 'operations': [{'op': 'set_boolean_return', 'target': {'regex': '.*'}, 'expect': False, 'value': True}]},
            'noop': {**P0_SPEC, 'operations': [{'op': 'set_string_resource', 'name': 'app_name', 'expect': 'A', 'value': 'A'}]},
            'duplicate': {**P0_SPEC, 'operations': [P0_SPEC['operations'][0], P0_SPEC['operations'][0]]},
            'empty': {**P0_SPEC, 'operations': []},
        }
        for name, spec in bad.items():
            with self.subTest(name):
                with self.assertRaises(core.Rejected):
                    transform.validate(spec)
        self.assertIs(transform.validate(copy.deepcopy(P0_SPEC))['spec_version'], 1)

    def test_diff_invariant_rejects_collateral_change(self):
        tree = self.tmp / 'c'; shutil.copytree(SYNTHETIC, tree)
        before, after = self.tmp / 'b.db', self.tmp / 'a.db'
        index.build(tree, before)
        res = transform.apply(P0_SPEC, tree, before)
        p = tree / 'smali/com/dexora/fixture/MainActivity.smali'
        p.write_text(p.read_text().replace('"UNCHANGED: READY"', '"UNCHANGED: OOPS"'))
        index.build(tree, after)
        with self.assertRaisesRegex(core.Rejected, 'Unexpected'):
            transform.check_diff(P0_SPEC, res['resolved'], before, after)

    def test_diff_invariant_requires_target_change(self):
        tree = self.tmp / 'u'; shutil.copytree(SYNTHETIC, tree)
        before, after = self.tmp / 'b2.db', self.tmp / 'a2.db'
        index.build(tree, before)
        resolved = transform.plan(P0_SPEC, tree, before)
        index.build(tree, after)  # nothing applied
        with self.assertRaisesRegex(core.Rejected, 'unchanged'):
            transform.check_diff(P0_SPEC, resolved, before, after)

    def test_cli_validate(self):
        transform.main(['validate', str(ROOT / 'specs/p0-fixture.json')])

    @unittest.skipUnless((REAL / 'AndroidManifest.xml').is_file(), 'real decoded fixture not captured')
    def test_real_decoded_fixture(self):
        out = transform.run(P0_SPEC, REAL, self.work())
        core.verify(out['tree'], core.manifest(REAL), True)


if __name__ == '__main__':
    unittest.main()
