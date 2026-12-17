"""P6: minimal stdio MCP server for Dexora (JSON-RPC 2.0, one message per line).

Tools let an AI client inspect a decoded fixture tree, validate specs, create offline plans and
apply a plan that a human has already approved. There is deliberately **no approve tool**: an
approval record is produced only by a person with `dexora plan approve`. Every path argument is
resolved inside the configured `--root` (symlink escapes rejected); outputs go to new directories.

Scope: the project-owned fixture only. Not a security boundary for hostile APKs.
"""
from pathlib import Path
import argparse, json, sys, tempfile, traceback

from . import __version__, core, index, plan, transform

PROTOCOL_VERSIONS = ('2025-06-18', '2025-03-26', '2024-11-05')
MAX_LINE = 1 << 20


def _obj(props, required):
    return {'type': 'object', 'properties': props, 'required': required, 'additionalProperties': False}


S = {'type': 'string'}
TOOLS = [
    {'name': 'index_summary', 'description': 'Summarize a decoded fixture tree: package, versions, label and table counts.',
     'inputSchema': _obj({'decoded': S}, ['decoded']), 'annotations': {'readOnlyHint': True}},
    {'name': 'find_methods', 'description': 'List indexed methods, optionally filtered by return type or by a string they use.',
     'inputSchema': _obj({'decoded': S, 'returns': S, 'uses_string': S}, ['decoded']), 'annotations': {'readOnlyHint': True}},
    {'name': 'resolve_selector', 'description': 'Resolve a P2 semantic selector; succeeds only if exactly one method matches.',
     'inputSchema': _obj({'decoded': S, 'selector': {'type': 'object'}}, ['decoded', 'selector']), 'annotations': {'readOnlyHint': True}},
    {'name': 'validate_spec', 'description': 'Validate a P2 transformation spec and dry-run it on a copy of the decoded tree.',
     'inputSchema': _obj({'decoded': S, 'spec': {'type': 'object'}}, ['decoded', 'spec']), 'annotations': {'readOnlyHint': True}},
    {'name': 'create_plan', 'description': 'Create a PENDING_APPROVAL plan from a goal with the offline planner and write it to a new JSON file. A human must approve it with `dexora plan approve` before it can be applied.',
     'inputSchema': _obj({'decoded': S, 'goal': S, 'output': S}, ['decoded', 'goal', 'output'])},
    {'name': 'apply_plan', 'description': 'Apply a human-approved plan to a copy of the decoded tree in a new output directory. Refuses without a matching approval record or on index drift.',
     'inputSchema': _obj({'plan': S, 'approval': S, 'decoded': S, 'output': S}, ['plan', 'approval', 'decoded', 'output'])},
]


class Server:
    def __init__(self, root):
        self.root = Path(root).resolve(strict=True)
        core.require(self.root.is_dir(), 'Root must be a directory')

    # ------------------------------------------------------------ paths
    def path(self, value, *, exists=True, new=False):
        core.require(isinstance(value, str) and 0 < len(value) < 4096 and '\x00' not in value, 'Invalid path')
        p = (self.root / value).resolve(strict=False)
        core.require(p == self.root or self.root in p.parents, 'Path is outside the server root')
        if exists:
            core.require(p.exists(), f'Not found: {value}')
        if new:
            core.require(not p.exists(), f'Output already exists: {value}')
            core.require(p.parent.is_dir(), 'Output parent directory missing')
        return p

    def _db(self, decoded, tmp):
        db = Path(tmp) / 'idx.db'
        index.build(self.path(decoded), db)
        return db

    # ------------------------------------------------------------ tools
    def index_summary(self, decoded):
        with tempfile.TemporaryDirectory() as t:
            con = index.connect(self._db(decoded, t))
            try:
                return index.summary(con)
            finally:
                con.close()

    def find_methods(self, decoded, returns=None, uses_string=None):
        with tempfile.TemporaryDirectory() as t:
            con = index.connect(self._db(decoded, t))
            try:
                ctx = plan.context(con)
            finally:
                con.close()
        ms = [m for m in ctx['methods'] if (returns is None or m['returns'] == returns)
              and (uses_string is None or uses_string in m['strings'])]
        return {'methods': ms[:200], 'truncated': len(ms) > 200}

    def resolve_selector(self, decoded, selector):
        transform._check_selector(selector)
        with tempfile.TemporaryDirectory() as t:
            con = index.connect(self._db(decoded, t))
            try:
                return transform.resolve(con, selector)
            finally:
                con.close()

    def validate_spec(self, decoded, spec):
        transform.validate(spec)
        with tempfile.TemporaryDirectory() as t:
            out = transform.run(spec, self.path(decoded), Path(t) / 'dry')
        return {'status': 'VALID', 'resolved': out['resolved'], 'changed_tables': out['changed_tables']}

    def create_plan(self, decoded, goal, output):
        dest = self.path(output, exists=False, new=True)
        core.require(dest.suffix == '.json', 'Plan output must be a .json file')
        p = plan.create_plan(goal, self.path(decoded))
        dest.write_text(json.dumps(p, indent=2, sort_keys=True) + '\n', encoding='utf-8')
        return {'status': p['status'], 'plan': output, 'plan_sha256': p['plan_sha256'], 'operations': p['spec']['operations'],
                'resolved': p['resolved'], 'next_step': 'A human reviews the plan and runs: dexora plan approve <plan> --approver <name> -o <approval.json>'}

    def apply_plan(self, plan_path, approval, decoded, output):
        dest = self.path(output, exists=False, new=True)
        p = json.loads(self.path(plan_path).read_text(encoding='utf-8'))
        a = json.loads(self.path(approval).read_text(encoding='utf-8'))
        res = plan.apply_plan(p, a, self.path(decoded), dest)
        return {'status': 'APPLIED', 'plan_sha256': res['plan_sha256'], 'tree': res['tree'].relative_to(self.root).as_posix(),
                'changed_tables': res['changed_tables']}

    def call(self, name, args):
        core.require(isinstance(args, dict), 'Arguments must be an object')
        tool = next((t for t in TOOLS if t['name'] == name), None)
        core.require(tool is not None, f'Unknown tool: {name}')
        schema = tool['inputSchema']
        core.require(set(args) <= set(schema['properties']), f'Unexpected arguments: {sorted(set(args) - set(schema["properties"]))}')
        core.require(set(schema['required']) <= set(args), f'Missing arguments: {sorted(set(schema["required"]) - set(args))}')
        for k, v in args.items():
            core.require(isinstance(v, dict) if schema['properties'][k].get('type') == 'object' else isinstance(v, str), f'Invalid type: {k}')
        if name == 'apply_plan':
            return self.apply_plan(args['plan'], args['approval'], args['decoded'], args['output'])
        return getattr(self, name)(**args)

    # ------------------------------------------------------------ JSON-RPC
    def handle(self, msg):
        """Return a response dict, or None for notifications."""
        if not isinstance(msg, dict) or msg.get('jsonrpc') != '2.0' or not isinstance(msg.get('method'), str):
            return _error(msg.get('id') if isinstance(msg, dict) else None, -32600, 'Invalid request')
        mid, method, params = msg.get('id'), msg['method'], msg.get('params') or {}
        if 'id' not in msg:
            return None  # notifications (e.g. notifications/initialized) need no reply
        if method == 'initialize':
            requested = params.get('protocolVersion') if isinstance(params, dict) else None
            version = requested if requested in PROTOCOL_VERSIONS else PROTOCOL_VERSIONS[0]
            return _result(mid, {'protocolVersion': version, 'capabilities': {'tools': {'listChanged': False}},
                                 'serverInfo': {'name': 'dexora', 'version': __version__},
                                 'instructions': 'Dexora works only on the project-owned fixture. Plans need human approval via the CLI before apply_plan.'})
        if method == 'ping':
            return _result(mid, {})
        if method == 'tools/list':
            return _result(mid, {'tools': TOOLS})
        if method == 'tools/call':
            if not isinstance(params, dict) or not isinstance(params.get('name'), str):
                return _error(mid, -32602, 'Invalid params')
            try:
                out = self.call(params['name'], params.get('arguments') or {})
                return _result(mid, {'content': [{'type': 'text', 'text': json.dumps(out, sort_keys=True)}], 'isError': False})
            except (core.Rejected, index.IndexError_, json.JSONDecodeError, OSError) as e:
                return _result(mid, {'content': [{'type': 'text', 'text': f'REJECTED: {e}'}], 'isError': True})
            except Exception:  # never crash the session; details go to stderr only
                traceback.print_exc(file=sys.stderr)
                return _error(mid, -32603, 'Internal error')
        return _error(mid, -32601, f'Method not found: {method}')

    def serve(self, stdin=sys.stdin, stdout=sys.stdout):
        for line in stdin:
            if not line.strip():
                continue
            if len(line) > MAX_LINE:
                resp = _error(None, -32600, 'Message too large')
            else:
                try:
                    resp = self.handle(json.loads(line))
                except json.JSONDecodeError:
                    resp = _error(None, -32700, 'Parse error')
                except Exception:  # never crash the session; details go to stderr only
                    traceback.print_exc(file=sys.stderr)
                    resp = _error(None, -32603, 'Internal error')
            if resp is not None:
                stdout.write(json.dumps(resp) + '\n')
                stdout.flush()


def _result(mid, result):
    return {'jsonrpc': '2.0', 'id': mid, 'result': result}


def _error(mid, code, message):
    return {'jsonrpc': '2.0', 'id': mid, 'error': {'code': code, 'message': message}}


def main(argv=None):
    p = argparse.ArgumentParser(prog='dexora mcp', description=__doc__.split('\n')[0])
    p.add_argument('--root', type=Path, required=True, help='Directory that all tool paths are confined to')
    a = p.parse_args(argv)
    Server(a.root).serve()
    return 0


if __name__ == '__main__':
    sys.exit(main())
