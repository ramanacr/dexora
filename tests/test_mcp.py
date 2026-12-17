"""P6: unified CLI and stdio MCP server."""
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from dexora import __version__, cli, mcp, plan

ROOT = Path(__file__).resolve().parents[1]
SYNTHETIC = ROOT / 'tests/data/synthetic-decoded'
GOAL = 'Rename the app to "Dexora Verified" and enable large text'


class McpTests(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.root = Path(t.name) / 'root'
        self.root.mkdir()
        shutil.copytree(SYNTHETIC, self.root / 'app')
        self.server = mcp.Server(self.root)
        self.ids = 0

    def rpc(self, method, params=None):
        self.ids += 1
        return self.server.handle({'jsonrpc': '2.0', 'id': self.ids, 'method': method, 'params': params or {}})

    def tool(self, name, **args):
        r = self.rpc('tools/call', {'name': name, 'arguments': args})['result']
        text = r['content'][0]['text']
        return (json.loads(text) if not r['isError'] else text), r['isError']

    def test_initialize_and_list(self):
        r = self.rpc('initialize', {'protocolVersion': '2025-06-18', 'capabilities': {}, 'clientInfo': {'name': 't', 'version': '1'}})
        self.assertEqual(r['result']['protocolVersion'], '2025-06-18')
        self.assertEqual(r['result']['serverInfo'], {'name': 'dexora', 'version': __version__})
        self.assertIsNone(self.server.handle({'jsonrpc': '2.0', 'method': 'notifications/initialized'}))
        names = {t['name'] for t in self.rpc('tools/list')['result']['tools']}
        self.assertEqual(names, {'index_summary', 'find_methods', 'resolve_selector', 'validate_spec', 'create_plan', 'apply_plan'})
        self.assertNotIn('approve', ' '.join(names))  # approval stays with a human
        self.assertEqual(self.rpc('nope')['error']['code'], -32601)
        self.assertEqual(self.server.handle({'id': 1})['error']['code'], -32600)

    def test_read_only_tools(self):
        s, err = self.tool('index_summary', decoded='app')
        self.assertFalse(err)
        self.assertEqual((s['package'], s['label']), ('com.dexora.fixture', 'Dexora Fixture'))
        m, _ = self.tool('find_methods', decoded='app', returns='Z')
        self.assertEqual([x['name'] for x in m['methods']], ['useLargeText'])
        r, _ = self.tool('resolve_selector', decoded='app', selector={'called_by': {'uses_string': 'UNCHANGED: READY'}})
        self.assertEqual(r['descriptor'], 'useLargeText()Z')
        spec = json.loads((ROOT / 'specs/p0-fixture.json').read_text())
        v, _ = self.tool('validate_spec', decoded='app', spec=spec)
        self.assertEqual(v['status'], 'VALID')
        bad, err = self.tool('validate_spec', decoded='app', spec=dict(spec, package='com.other'))
        self.assertTrue(err)
        self.assertIn('REJECTED', bad)

    def test_plan_requires_human_approval(self):
        p, err = self.tool('create_plan', decoded='app', goal=GOAL, output='plan.json')
        self.assertFalse(err)
        self.assertEqual(p['status'], 'PENDING_APPROVAL')
        forged = {'approval_version': 1, 'decision': 'APPROVED', 'plan_sha256': '0' * 64, 'approver': 'x', 'approved_at': 'y'}
        (self.root / 'forged.json').write_text(json.dumps(forged))
        out, err = self.tool('apply_plan', plan='plan.json', approval='forged.json', decoded='app', output='out1')
        self.assertTrue(err)
        self.assertIn('different plan', out)
        # Human approval via the CLI, then the AI client may apply.
        self.assertEqual(cli.main(['plan', 'approve', str(self.root / 'plan.json'), '--approver', 'Fixture Owner',
                                   '-o', str(self.root / 'approval.json')]), 0)
        out, err = self.tool('apply_plan', plan='plan.json', approval='approval.json', decoded='app', output='out2')
        self.assertFalse(err, out)
        self.assertEqual(out['tree'], 'out2/apply/tree')
        self.assertIn('Dexora Verified', (self.root / 'out2/apply/tree/res/values/strings.xml').read_text())
        self.assertIn('Dexora Fixture', (self.root / 'app/res/values/strings.xml').read_text())  # input untouched
        again, err = self.tool('apply_plan', plan='plan.json', approval='approval.json', decoded='app', output='out2')
        self.assertTrue(err)

    def test_paths_confined_to_root(self):
        outside = self.root.parent / 'outside'
        shutil.copytree(SYNTHETIC, outside)
        for path in ('../outside', str(outside), 'app/../../outside'):
            with self.subTest(path=path):
                msg, err = self.tool('index_summary', decoded=path)
                self.assertTrue(err)
                self.assertIn('outside the server root', msg)
        if hasattr(os, 'symlink'):
            try:
                os.symlink(outside, self.root / 'link', target_is_directory=True)
            except OSError:
                return
            msg, err = self.tool('index_summary', decoded='link')
            self.assertTrue(err)

    def test_argument_validation(self):
        for name, args in [('index_summary', {}), ('index_summary', {'decoded': 'app', 'extra': 'x'}),
                           ('index_summary', {'decoded': 3}), ('unknown', {})]:
            with self.subTest(name=name, args=args):
                _, err = self.tool(name, **args)
                self.assertTrue(err)

    def test_stdio_session(self):
        lines = [json.dumps({'jsonrpc': '2.0', 'id': 1, 'method': 'initialize', 'params': {'protocolVersion': '2024-11-05'}}),
                 json.dumps({'jsonrpc': '2.0', 'method': 'notifications/initialized'}),
                 'not json',
                 json.dumps({'jsonrpc': '2.0', 'id': 2, 'method': 'tools/call',
                             'params': {'name': 'index_summary', 'arguments': {'decoded': 'app'}}})]
        out = io.StringIO()
        self.server.serve(io.StringIO('\n'.join(lines) + '\n'), out)
        resp = [json.loads(x) for x in out.getvalue().splitlines()]
        self.assertEqual([r.get('id') for r in resp], [1, None, 2])
        self.assertEqual(resp[0]['result']['protocolVersion'], '2024-11-05')
        self.assertEqual(resp[1]['error']['code'], -32700)
        self.assertFalse(resp[2]['result']['isError'])

    def test_subprocess_server(self):
        msg = json.dumps({'jsonrpc': '2.0', 'id': 7, 'method': 'tools/list'}) + '\n'
        r = subprocess.run([sys.executable, '-m', 'dexora', 'mcp', '--root', str(self.root)], input=msg,
                           capture_output=True, text=True, timeout=60, cwd=ROOT)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(json.loads(r.stdout)['id'], 7)


class CliTests(unittest.TestCase):
    def test_help_version_and_dispatch(self):
        self.assertEqual(cli.main([]), 0)
        self.assertEqual(cli.main(['--version']), 0)
        self.assertEqual(cli.main(['bogus']), 2)
        self.assertEqual(cli.main(['transform', 'validate', str(ROOT / 'specs/p0-fixture.json')]), 0)
        with tempfile.TemporaryDirectory() as t:
            db = Path(t) / 'i.db'
            self.assertEqual(cli.main(['index', 'build', str(SYNTHETIC), str(db)]), 0)

    def test_pyproject_entry_point(self):
        text = (ROOT / 'pyproject.toml').read_text()
        self.assertIn('dexora = "dexora.cli:main"', text)
        self.assertIn(f'version = "{__version__}"', text)
        self.assertIn('dependencies = []', text)


if __name__ == '__main__':
    unittest.main()
