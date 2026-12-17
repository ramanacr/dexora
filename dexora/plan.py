"""P3: plan generation with explicit, hash-bound human approval.

A *plan* turns a natural-language goal into a P2 transformation spec for the project-owned
fixture. Planner output is untrusted: it is validated by `transform.validate`, dry-run on a
disposable copy (exactly-one resolution, preconditions, index-diff invariant, postconditions)
and bound to the index digest of the tree it was planned against. Nothing is applied until an
approval record naming the exact plan hash exists, and `apply_plan` refuses on any hash or
index drift.

Providers:
- `offline` (default): deterministic, rule-based, no network. Supports rename-app, enable
  large text, and replace-literal goals.
- `claude`: optional; uses the official `anthropic` SDK (imported lazily; not a project
  dependency) with structured JSON output. Its output gets the same validation as any other.
"""
from pathlib import Path
import argparse, datetime, hashlib, json, re, shutil, sys, tempfile

from . import core, index, transform

PLAN_VERSION = 1
APPROVAL_VERSION = 1
CLAUDE_MODEL = 'claude-opus-5-5'
MAX_GOAL = 500
require = core.require
Rejected = core.Rejected


def canonical(obj):
    return json.dumps(obj, sort_keys=True, separators=(',', ':'), ensure_ascii=True)


def plan_hash(plan):
    return hashlib.sha256(canonical({k: v for k, v in plan.items() if k != 'plan_sha256'}).encode()).hexdigest()


# ---------------------------------------------------------------- index context
def context(con):
    """Compact, deterministic description of the indexed app for a planner."""
    methods = []
    for mid, cls, name, desc, returns, shp in con.execute(
            'SELECT id, class, name, descriptor, returns, shape FROM methods ORDER BY class, descriptor'):
        refs = con.execute('SELECT kind, target FROM refs WHERE method_id=? ORDER BY idx', (mid,)).fetchall()
        methods.append({'class': cls, 'name': name, 'descriptor': desc, 'returns': returns, 'shape': shp,
                        'strings': [t for k, t in refs if k == 'string'],
                        'calls': [t for k, t in refs if k == 'invoke']})
    strings = [{'name': n, 'qualifier': q, 'value': v} for n, q, v in con.execute(
        "SELECT name, qualifier, value FROM resources WHERE type='string' ORDER BY name, qualifier")]
    app = con.execute('SELECT package, label FROM app').fetchone()
    return {'package': app[0], 'label': app[1], 'string_resources': strings, 'methods': methods}


# ---------------------------------------------------------------- offline provider
_QUOTED = r'["\u201c]([^"\u201d]{1,80})["\u201d]'


class OfflineProvider:
    name = 'offline'
    model = 'rules-v1'

    def propose(self, goal, ctx):
        ops, matched = [], False
        g = goal.strip()
        m = re.search(r'(?i)\b(?:rename|rebrand)\b[^"\u201c]*\bto\s+' + _QUOTED, g)
        if m:
            matched = True
            current = [s for s in ctx['string_resources'] if s['name'] == 'app_name' and s['qualifier'] == '']
            require(len(current) == 1, 'No default app_name string resource')
            ops.append({'op': 'set_string_resource', 'name': 'app_name', 'expect': current[0]['value'], 'value': m[1]})
        if re.search(r'(?i)\b(enable|turn on|switch on)\b.*\blarge text\b', g):
            matched = True
            ops.append(self._large_text(ctx))
        for a, b in re.findall(r'(?i)\breplace\s+' + _QUOTED + r'\s+with\s+' + _QUOTED, g):
            matched = True
            users = [m_ for m_ in ctx['methods'] if a in m_['strings']]
            require(len(users) == 1, f'Literal used by {len(users)} methods')
            ops.append({'op': 'replace_string_literal', 'target': {'uses_string': a},
                        'expect': a, 'value': b, 'count': users[0]['strings'].count(a)})
        require(matched, 'Offline planner does not understand this goal')
        return {'rationale': 'Deterministic rule-based plan.', 'spec': {
            'spec_version': transform.SPEC_VERSION, 'package': ctx['package'],
            'description': f'Planned from goal: {g[:200]}', 'operations': ops}}

    @staticmethod
    def _large_text(ctx):
        off = 'const/4 0x0|return'
        flags = [m for m in ctx['methods'] if m['returns'] == 'Z' and m['shape'] == off]
        cands = []
        for f in flags:
            member = f"{f['class']}->{f['descriptor']}"
            for caller in ctx['methods']:
                if member in caller['calls']:
                    cands += [(f, s) for s in caller['strings'] if 'LARGE' in s.upper()]
        require(len(cands) == 1, f'Large-text flag is ambiguous or missing ({len(cands)} candidates)')
        return {'op': 'set_boolean_return', 'target': {'returns': 'Z', 'shape': off, 'called_by': {'uses_string': cands[0][1]}},
                'expect': False, 'value': True}


# ---------------------------------------------------------------- Claude provider (optional)
SYSTEM_PROMPT = """You write transformation specs for Dexora, a tool that modifies one project-owned Android test fixture.
Return a spec that achieves the user's goal using only these operations:
- set_string_resource: {"op","name","expect","value"} (optional "qualifier"). "expect" is the current value.
- set_boolean_return: {"op","target","expect","value"} where expect/value are booleans.
- replace_string_literal: {"op","target","expect","value","count"}.
A target is a selector object using keys: class, name, descriptor, returns, shape, uses_string, calls, called_by (nested selector).
Prefer semantic selectors (returns, shape, uses_string, called_by) over names so the spec survives renames.
Each selector must match exactly one method in the provided index. Text values may only contain letters, digits, spaces and .,:;!?()-_+/ and be at most 80 characters.
Spec shape: {"spec_version":1,"package":<package>,"description":<short>,"operations":[...]}.
If the goal cannot be met with these operations, return an empty operations list and explain why in rationale."""

OUTPUT_SCHEMA = {
    'type': 'object',
    'properties': {'rationale': {'type': 'string'}, 'spec_json': {'type': 'string'}},
    'required': ['rationale', 'spec_json'],
    'additionalProperties': False,
}


class ClaudeProvider:
    name = 'claude'

    def __init__(self, client=None, model=CLAUDE_MODEL):
        if client is None:
            try:
                import anthropic  # optional dependency, imported only when this provider is used
            except ImportError as e:
                raise Rejected('The claude provider needs the optional anthropic package') from e
            client = anthropic.Anthropic()
        self.client, self.model = client, model
        self.request_id = None

    def propose(self, goal, ctx):
        response = self.client.beta.messages.create(
            model=self.model,
            max_tokens=8000,
            betas=['server-side-fallback-2026-07-01'],
            fallbacks='default',
            thinking={'type': 'adaptive'},
            output_config={'effort': 'high', 'format': {'type': 'json_schema', 'schema': OUTPUT_SCHEMA}},
            system=SYSTEM_PROMPT,
            messages=[{'role': 'user', 'content': 'Index of the app:\n' + canonical(ctx) + '\n\nGoal:\n' + goal}],
        )
        self.request_id = getattr(response, '_request_id', None)
        self.model = getattr(response, 'model', None) or self.model
        require(response.stop_reason != 'refusal', 'Planner declined the request')
        require(response.stop_reason == 'end_turn', f'Planner stopped early: {response.stop_reason}')
        text = next((b.text for b in response.content if getattr(b, 'type', None) == 'text'), None)
        require(text is not None, 'Planner returned no text')
        try:
            out = json.loads(text)
            spec = json.loads(out['spec_json'])
        except (ValueError, KeyError, TypeError) as e:
            raise Rejected('Planner output is not valid JSON') from e
        require(isinstance(out.get('rationale'), str), 'Planner rationale missing')
        return {'rationale': out['rationale'][:2000], 'spec': spec}


PROVIDERS = {'offline': OfflineProvider, 'claude': ClaudeProvider}


# ---------------------------------------------------------------- plan / approve / apply
def create_plan(goal, decoded, provider=None):
    """Index the tree, ask the provider for a spec, then validate and dry-run it. Writes nothing to `decoded`."""
    require(isinstance(goal, str) and 0 < len(goal.strip()) <= MAX_GOAL, f'Goal must be 1-{MAX_GOAL} characters')
    provider = provider or OfflineProvider()
    core.manifest(decoded)
    with tempfile.TemporaryDirectory() as t:
        db = Path(t) / 'plan.db'
        index.build(decoded, db)
        con = index.connect(db)
        try:
            ctx = context(con)
        finally:
            con.close()
        digest = index.digest(db)
        proposal = provider.propose(goal, ctx)
        spec = transform.validate(proposal['spec'])
        dry = transform.run(spec, decoded, Path(t) / 'dry')
    plan = {'plan_version': PLAN_VERSION, 'goal': goal.strip(), 'provider': provider.name,
            'model': getattr(provider, 'model', None), 'index_digest': digest,
            'rationale': proposal['rationale'], 'spec': spec, 'resolved': dry['resolved'],
            'changed_tables': dry['changed_tables'], 'status': 'PENDING_APPROVAL'}
    plan['plan_sha256'] = plan_hash(plan)
    return plan


def check_plan(plan):
    require(isinstance(plan, dict) and plan.get('plan_version') == PLAN_VERSION, 'Unsupported plan')
    require(plan.get('plan_sha256') == plan_hash(plan), 'Plan hash mismatch (plan was modified)')
    transform.validate(plan['spec'])
    return plan


def approve(plan, approver, now=None):
    """Explicit approval record bound to one plan hash. The caller must be a human decision."""
    check_plan(plan)
    require(isinstance(approver, str) and re.fullmatch(r'[A-Za-z0-9 ._@-]{1,80}', approver or ''), 'Invalid approver')
    when = (now or datetime.datetime.now(datetime.timezone.utc)).strftime('%Y-%m-%dT%H:%M:%SZ')
    return {'approval_version': APPROVAL_VERSION, 'decision': 'APPROVED', 'plan_sha256': plan['plan_sha256'],
            'approver': approver, 'approved_at': when}


def apply_plan(plan, approval, decoded, workdir):
    """Apply an approved plan to a copy of `decoded` in `workdir`; refuses on any mismatch or drift."""
    check_plan(plan)
    require(isinstance(approval, dict) and approval.get('approval_version') == APPROVAL_VERSION, 'Missing approval')
    require(approval.get('decision') == 'APPROVED', 'Plan not approved')
    require(approval.get('plan_sha256') == plan['plan_sha256'], 'Approval is for a different plan')
    work = Path(workdir)
    work.mkdir(parents=True, exist_ok=True)
    probe = work / 'current.db'
    index.build(decoded, probe)
    require(index.digest(probe) == plan['index_digest'], 'Index drift: tree differs from the planned tree')
    out = transform.run(plan['spec'], decoded, work / 'apply')
    require(out['resolved'] == plan['resolved'], 'Resolution differs from the approved plan')
    return {'plan_sha256': plan['plan_sha256'], 'resolved': out['resolved'],
            'changed_tables': out['changed_tables'], 'tree': out['tree']}


def _read(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def _write(path, obj):
    Path(path).write_text(json.dumps(obj, indent=2, sort_keys=True) + '\n', encoding='utf-8')


def main(argv=None):
    p = argparse.ArgumentParser(prog='python -m dexora.plan', description=__doc__.split('\n')[0])
    sub = p.add_subparsers(dest='cmd', required=True)
    c = sub.add_parser('create'); c.add_argument('decoded', type=Path); c.add_argument('goal')
    c.add_argument('-o', '--output', type=Path, required=True); c.add_argument('--provider', choices=sorted(PROVIDERS), default='offline')
    a_ = sub.add_parser('approve'); a_.add_argument('plan', type=Path); a_.add_argument('--approver', required=True)
    a_.add_argument('-o', '--output', type=Path, required=True)
    x = sub.add_parser('apply'); x.add_argument('plan', type=Path); x.add_argument('approval', type=Path)
    x.add_argument('decoded', type=Path); x.add_argument('--out', type=Path, required=True)
    a = p.parse_args(argv)
    try:
        if a.cmd == 'create':
            plan = create_plan(a.goal, a.decoded, PROVIDERS[a.provider]())
            _write(a.output, plan)
            print(json.dumps({'status': plan['status'], 'plan_sha256': plan['plan_sha256'], 'resolved': plan['resolved']}, indent=2))
        elif a.cmd == 'approve':
            plan = _read(a.plan)
            print(json.dumps({'plan_sha256': plan.get('plan_sha256'), 'goal': plan.get('goal'), 'operations': plan.get('spec', {}).get('operations')}, indent=2))
            _write(a.output, approve(plan, a.approver))
            print('APPROVED')
        else:
            require(not a.out.exists(), 'Output directory already exists')
            res = apply_plan(_read(a.plan), _read(a.approval), a.decoded, a.out)
            print(json.dumps({'status': 'APPLIED', 'plan_sha256': res['plan_sha256'], 'tree': str(res['tree']),
                              'changed_tables': res['changed_tables']}, indent=2))
    except Rejected as e:
        print(f'REJECTED: {e}', file=sys.stderr)
        return 2
    return 0


if __name__ == '__main__':
    sys.exit(main())
