"""P3 plan/approval tests. No network: the Claude provider is exercised with a fake client."""
import copy
import datetime
import json
import shutil
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from dexora import core, plan, transform

ROOT = Path(__file__).resolve().parents[1]
TREES = [p for p in (ROOT / 'tests/data/synthetic-decoded', ROOT / 'tests/data/fixture-decoded') if p.exists()]
SYNTHETIC = TREES[0]
P0_SPEC = json.loads((ROOT / 'specs/p0-fixture.json').read_text())
GOAL = 'Rename the app to "Dexora Verified" and enable large text'
NOW = datetime.datetime(2026, 12, 17, tzinfo=datetime.timezone.utc)


class FakeMessages:
    def __init__(self, response):
        self.response, self.calls = response, []

    def create(self, **kw):
        self.calls.append(kw)
        return self.response


def fake_client(text=None, stop_reason='end_turn'):
    content = [SimpleNamespace(type='thinking', thinking=''), SimpleNamespace(type='text', text=text)] if text else []
    msgs = FakeMessages(SimpleNamespace(stop_reason=stop_reason, content=content, model='claude-opus-5-5', _request_id='req_test'))
    return SimpleNamespace(beta=SimpleNamespace(messages=msgs)), msgs


class PlanTests(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.tmp = Path(t.name)

    def test_offline_plan_reproduces_p0_spec_on_every_tree(self):
        for tree in TREES:
            with self.subTest(tree=tree.name):
                p = plan.create_plan(GOAL, tree)
                self.assertEqual(p['spec']['operations'], P0_SPEC['operations'])
                self.assertEqual(p['status'], 'PENDING_APPROVAL')
                self.assertEqual(p['plan_sha256'], plan.plan_hash(p))
                self.assertEqual(p['resolved'][1]['descriptor'], 'useLargeText()Z')

    def test_plan_is_deterministic_and_does_not_modify_input(self):
        before = core.content_snapshot(SYNTHETIC)
        self.assertEqual(plan.create_plan(GOAL, SYNTHETIC), plan.create_plan(GOAL, SYNTHETIC))
        self.assertEqual(core.content_snapshot(SYNTHETIC), before)

    def test_offline_replace_literal(self):
        p = plan.create_plan('Replace "UNCHANGED: READY" with "UNCHANGED: OK"', SYNTHETIC)
        op = p['spec']['operations'][0]
        self.assertEqual((op['op'], op['target'], op['count']), ('replace_string_literal', {'uses_string': 'UNCHANGED: READY'}, 1))

    def test_offline_rejects_unknown_or_unsafe_goals(self):
        for goal in ('Delete all permissions', '', 'x' * 501, 'Rename the app to "<script>"'):
            with self.subTest(goal=goal[:20]), self.assertRaises(core.Rejected):
                plan.create_plan(goal, SYNTHETIC)

    def test_approval_is_required_and_bound_to_plan_hash(self):
        p = plan.create_plan(GOAL, SYNTHETIC)
        ok = plan.approve(p, 'Fixture Owner', NOW)
        self.assertEqual(ok['approved_at'], '2026-12-17T00:00:00Z')
        res = plan.apply_plan(p, ok, SYNTHETIC, self.tmp / 'a')
        self.assertIn('const/4 v0, 0x1', (res['tree'] / 'smali/com/dexora/fixture/MainActivity.smali').read_text())
        core.verify(res['tree'], core.manifest(SYNTHETIC), True)

        with self.assertRaisesRegex(core.Rejected, 'Missing approval'):
            plan.apply_plan(p, None, SYNTHETIC, self.tmp / 'b')
        other = plan.create_plan('Enable large text', SYNTHETIC)
        with self.assertRaisesRegex(core.Rejected, 'different plan'):
            plan.apply_plan(other, ok, SYNTHETIC, self.tmp / 'c')
        denied = dict(ok, decision='REJECTED')
        with self.assertRaisesRegex(core.Rejected, 'not approved'):
            plan.apply_plan(p, denied, SYNTHETIC, self.tmp / 'd')

    def test_tampered_plan_is_refused(self):
        p = plan.create_plan(GOAL, SYNTHETIC)
        ok = plan.approve(p, 'Fixture Owner', NOW)
        bad = copy.deepcopy(p)
        bad['spec']['operations'][0]['value'] = 'Dexora Evil'
        with self.assertRaisesRegex(core.Rejected, 'hash mismatch'):
            plan.apply_plan(bad, ok, SYNTHETIC, self.tmp / 'x')
        bad['plan_sha256'] = plan.plan_hash(bad)  # re-hashed, but approval names the original
        with self.assertRaisesRegex(core.Rejected, 'different plan'):
            plan.apply_plan(bad, ok, SYNTHETIC, self.tmp / 'y')

    def test_index_drift_is_refused(self):
        tree = self.tmp / 'tree'
        shutil.copytree(SYNTHETIC, tree)
        p = plan.create_plan(GOAL, tree)
        ok = plan.approve(p, 'Fixture Owner', NOW)
        s = tree / 'smali/com/dexora/fixture/MainActivity.smali'
        s.write_text(s.read_text().replace('UNCHANGED: READY', 'UNCHANGED: DRIFT'))
        with self.assertRaisesRegex(core.Rejected, 'Index drift'):
            plan.apply_plan(p, ok, tree, self.tmp / 'z')

    def test_claude_provider_request_and_validation(self):
        out = json.dumps({'rationale': 'semantic selectors', 'spec_json': json.dumps(P0_SPEC)})
        client, msgs = fake_client(out)
        p = plan.create_plan(GOAL, SYNTHETIC, plan.ClaudeProvider(client))
        self.assertEqual((p['provider'], p['model']), ('claude', 'claude-opus-5-5'))
        self.assertEqual(p['spec'], P0_SPEC)
        kw = msgs.calls[0]
        self.assertEqual(kw['model'], 'claude-opus-5-5')
        self.assertEqual(kw['thinking'], {'type': 'adaptive'})
        self.assertEqual(kw['output_config']['format']['type'], 'json_schema')
        self.assertEqual((kw['betas'], kw['fallbacks']), (['server-side-fallback-2026-07-01'], 'default'))
        self.assertIn(GOAL, kw['messages'][0]['content'])

    def test_claude_output_is_untrusted(self):
        evil = copy.deepcopy(P0_SPEC)
        evil['package'] = 'com.example.other'
        ambiguous = copy.deepcopy(P0_SPEC)
        ambiguous['operations'][1]['target'] = {'returns': 'V'}
        cases = {
            'refusal': fake_client(None, 'refusal'),
            'truncated': fake_client('{"rationale":"x"', 'max_tokens'),
            'not json': fake_client('nope'),
            'bad spec json': fake_client(json.dumps({'rationale': 'x', 'spec_json': '{'})),
            'wrong package': fake_client(json.dumps({'rationale': 'x', 'spec_json': json.dumps(evil)})),
            'ambiguous selector': fake_client(json.dumps({'rationale': 'x', 'spec_json': json.dumps(ambiguous)})),
            'empty operations': fake_client(json.dumps({'rationale': 'x', 'spec_json': json.dumps(dict(P0_SPEC, operations=[]))})),
        }
        for name, (client, _) in cases.items():
            with self.subTest(name), self.assertRaises(core.Rejected):
                plan.create_plan(GOAL, SYNTHETIC, plan.ClaudeProvider(client))

    def test_cli_create_approve_apply(self):
        pj, aj = self.tmp / 'plan.json', self.tmp / 'approval.json'
        self.assertEqual(plan.main(['create', str(SYNTHETIC), GOAL, '-o', str(pj)]), 0)
        self.assertEqual(plan.main(['approve', str(pj), '--approver', 'Fixture Owner', '-o', str(aj)]), 0)
        self.assertEqual(plan.main(['apply', str(pj), str(aj), str(SYNTHETIC), '--out', str(self.tmp / 'out')]), 0)
        self.assertEqual(plan.main(['apply', str(pj), str(aj), str(SYNTHETIC), '--out', str(self.tmp / 'out')]), 2)


if __name__ == '__main__':
    unittest.main()
