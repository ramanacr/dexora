"""P2: structured, fail-closed transformations with index-backed semantic matching.

A transformation spec (JSON) lists operations. Method targets are selected by semantic
selectors (return type, opcode shape, string usage, call relations) resolved against the P1
index of the decoded tree; each selector must resolve to exactly one method. Every operation
checks its precondition before any file is written, and `verify` checks postconditions and
that the index changed only where the spec allows.
"""
from pathlib import Path
import argparse, json, re, shutil, sys, tempfile
import xml.etree.ElementTree as ET

from . import core, index

SPEC_VERSION = 1
OPS = {'set_string_resource', 'set_boolean_return', 'replace_string_literal'}
SELECTOR_KEYS = {'class', 'name', 'descriptor', 'returns', 'shape', 'uses_string', 'calls', 'called_by'}
SAFE_TEXT = re.compile(r'[A-Za-z0-9 .,:;!?()\-_+/]{1,80}')
SAFE_NAME = re.compile(r'[a-z][a-z0-9_]{0,63}')
QUALIFIER = re.compile(r'(|[a-z0-9-]{1,40})')

Rejected = core.Rejected
require = core.require


# ---------------------------------------------------------------- spec validation
def _check_selector(sel, depth=0):
    require(isinstance(sel, dict) and sel, 'Selector must be a non-empty object')
    require(set(sel) <= SELECTOR_KEYS, f'Unknown selector keys: {sorted(set(sel) - SELECTOR_KEYS)}')
    require(depth < 3, 'Selector nesting too deep')
    for k in ('called_by', 'calls'):
        if k in sel:
            if k == 'called_by':
                _check_selector(sel[k], depth + 1)
            else:
                require(isinstance(sel[k], str) and '->' in sel[k], 'calls must be a member reference')
    for k in ('class', 'name', 'descriptor', 'returns', 'shape', 'uses_string'):
        if k in sel:
            require(isinstance(sel[k], str) and 0 < len(sel[k]) <= 200, f'Invalid selector value: {k}')


def validate(spec):
    """Structural validation; raises Rejected. Returns the spec unchanged."""
    require(isinstance(spec, dict), 'Spec must be an object')
    require(set(spec) <= {'spec_version', 'package', 'description', 'operations'}, 'Unexpected top-level spec keys')
    require(isinstance(spec.get('description', ''), str) and len(spec.get('description', '')) <= 500, 'Invalid description')
    require(spec.get('spec_version') == SPEC_VERSION, 'Unsupported spec version')
    require(spec.get('package') == core.PACKAGE, 'Spec package is outside P2 scope')
    ops = spec.get('operations')
    require(isinstance(ops, list) and 0 < len(ops) <= 16, 'Spec needs 1-16 operations')
    for op in ops:
        require(isinstance(op, dict) and op.get('op') in OPS, f'Unknown operation: {op.get("op") if isinstance(op, dict) else op}')
        kind = op['op']
        if kind == 'set_string_resource':
            require(set(op) <= {'op', 'name', 'qualifier', 'expect', 'value'}, 'Unexpected keys in set_string_resource')
            require(isinstance(op.get('name'), str) and SAFE_NAME.fullmatch(op['name']), 'Invalid resource name')
            require(QUALIFIER.fullmatch(op.get('qualifier', '')) is not None, 'Invalid qualifier')
            for k in ('expect', 'value'):
                require(isinstance(op.get(k), str) and SAFE_TEXT.fullmatch(op[k]), f'Unsafe or missing text: {k}')
        elif kind == 'set_boolean_return':
            require(set(op) <= {'op', 'target', 'expect', 'value'}, 'Unexpected keys in set_boolean_return')
            _check_selector(op.get('target'))
            require(isinstance(op.get('expect'), bool) and isinstance(op.get('value'), bool), 'Boolean expect/value required')
        else:
            require(set(op) <= {'op', 'target', 'expect', 'value', 'count'}, 'Unexpected keys in replace_string_literal')
            _check_selector(op.get('target'))
            for k in ('expect', 'value'):
                require(isinstance(op.get(k), str) and SAFE_TEXT.fullmatch(op[k]), f'Unsafe or missing text: {k}')
            require(isinstance(op.get('count', 1), int) and 1 <= op.get('count', 1) <= 8, 'count must be 1-8')
        require(op.get('expect') != op.get('value'), 'Operation is a no-op')
    keys = [json.dumps({k: v for k, v in o.items() if k not in ('expect', 'value', 'count')}, sort_keys=True) for o in ops]
    require(len(keys) == len(set(keys)), 'Duplicate operation target')
    return spec


def load(path):
    return validate(json.loads(Path(path).read_text(encoding='utf-8')))


# ---------------------------------------------------------------- semantic matching
def _methods(con):
    rows = con.execute('SELECT id, class, name, descriptor, returns, shape FROM methods ORDER BY id').fetchall()
    return [dict(zip(('id', 'class', 'name', 'descriptor', 'returns', 'shape'), r)) for r in rows]


def _matches(con, m, sel):
    for k in ('class', 'name', 'descriptor', 'returns', 'shape'):
        if k in sel and m[k] != sel[k]:
            return False
    if 'uses_string' in sel and not con.execute("SELECT 1 FROM refs WHERE method_id=? AND kind='string' AND target=?",
                                                 (m['id'], sel['uses_string'])).fetchone():
        return False
    if 'calls' in sel and not con.execute("SELECT 1 FROM refs WHERE method_id=? AND kind='invoke' AND target=?",
                                          (m['id'], sel['calls'])).fetchone():
        return False
    if 'called_by' in sel:
        member = f"{m['class']}->{m['descriptor']}"
        caller_ids = [r[0] for r in con.execute("SELECT DISTINCT method_id FROM refs WHERE kind='invoke' AND target=?", (member,))]
        by_id = {x['id']: x for x in _methods(con)}
        if not any(_matches(con, by_id[i], sel['called_by']) for i in caller_ids):
            return False
    return True


def resolve(con, selector):
    """Return the single method matching the selector, or raise."""
    found = [m for m in _methods(con) if _matches(con, m, selector)]
    require(len(found) == 1, f'Selector matched {len(found)} methods: {json.dumps(selector, sort_keys=True)}')
    m = found[0]
    return {'class': m['class'], 'descriptor': m['descriptor'], 'shape': m['shape']}


def _smali_file(root, cls):
    rel = cls[1:-1] + '.smali'
    found = sorted(p for p in Path(root).glob('smali*/' + rel))
    require(len(found) == 1, f'Expected one smali file for {cls}')
    return found[0]


def _string_resources(root, name, qualifier):
    folder = 'values' + (f'-{qualifier}' if qualifier else '')
    hits = []
    for p in sorted((Path(root) / 'res' / folder).glob('*.xml')):
        data = p.read_bytes()
        require(b'<!DOCTYPE' not in data and b'<!ENTITY' not in data, 'DTD/entity declarations rejected')
        tree = ET.ElementTree(ET.fromstring(data))
        for e in tree.getroot():
            if e.tag == 'string' and e.get('name') == name:
                hits.append((p, tree, e))
    require(len(hits) == 1, f'String resource {name} ({qualifier or "default"}) missing or ambiguous')
    return hits[0]


def _method_block(source, descriptor):
    pattern = r'(?m)^\.method[^\n]*\s' + re.escape(descriptor) + r'\s*\n([\s\S]*?)^\.end method\s*$'
    found = list(re.finditer(pattern, source))
    require(len(found) == 1, f'Method {descriptor} missing or ambiguous in smali')
    return found[0]


def _replace_literal(source, descriptor, expect, value, count):
    m = _method_block(source, descriptor)
    body = m.group(1)
    pat = re.compile(r'(?m)^(\s*const-string(?:/jumbo)?\s+[vp]\d+,\s*)"' + re.escape(expect) + r'"(\s*)$')
    require(len(pat.findall(body)) == count, f'Expected {count} occurrence(s) of the literal')
    require(not re.search(r'"' + re.escape(value) + r'"', body), 'Replacement literal already present')
    updated = pat.sub(lambda x: x[1] + '"' + value + '"' + x[2], body)
    return source[:m.start(1)] + updated + source[m.end(1):]


# ---------------------------------------------------------------- plan / apply / verify
def plan(spec, decoded, db):
    """Resolve every operation against the index and check preconditions; writes nothing."""
    validate(spec)
    core.manifest(decoded)
    con = index.connect(db)
    try:
        resolved = []
        for op in spec['operations']:
            item = {'op': op['op']}
            if op['op'] == 'set_string_resource':
                path, _, e = _string_resources(decoded, op['name'], op.get('qualifier', ''))
                require(e.text == op['expect'] and len(e) == 0, f'Resource {op["name"]} precondition failed')
                item.update(file=path.relative_to(decoded).as_posix(), name=op['name'])
            else:
                t = resolve(con, op['target'])
                if op['op'] == 'set_boolean_return':
                    require(t['descriptor'].endswith(')Z'), 'Target does not return boolean')
                    require(t['shape'] == f'const/4 0x{int(op["expect"])}|return', 'Boolean return precondition failed')
                item.update(t)
                item['file'] = _smali_file(decoded, t['class']).relative_to(decoded).as_posix()
            resolved.append(item)
        return resolved
    finally:
        con.close()


def apply(spec, decoded, db):
    """Resolve and check everything first, then write. Caller uses a disposable workspace."""
    resolved = plan(spec, decoded, db)
    canonical = core.manifest(decoded)
    edits = {}
    for op, r in zip(spec['operations'], resolved):
        path = Path(decoded) / r['file']
        if op['op'] == 'set_string_resource':
            _, tree, e = _string_resources(decoded, op['name'], op.get('qualifier', ''))
            e.text = op['value']
            edits[path] = ('xml', tree)
        else:
            source = edits[path][1] if path in edits else path.read_text(encoding='utf-8')
            if op['op'] == 'set_boolean_return':
                source = core.change_method(source, int(op['expect']), int(op['value']), r['class'], r['descriptor'])
            else:
                source = _replace_literal(source, r['descriptor'], op['expect'], op['value'], op.get('count', 1))
            edits[path] = ('text', source)
    for path, (kind, payload) in sorted(edits.items()):
        if kind == 'xml':
            payload.write(path, encoding='utf-8', xml_declaration=True)
        else:
            path.write_text(payload, encoding='utf-8')
    return {'manifest': canonical, 'resolved': resolved}


def allowed_changes(spec, resolved):
    """Index tables each operation may change (with the rows' identity), for the diff invariant."""
    allowed = {'files': set(), 'resources': set(), 'methods': set(), 'instructions': set(), 'refs': set(), 'app': False}
    for op, r in zip(spec['operations'], resolved):
        allowed['files'].add(r['file'])
        if op['op'] == 'set_string_resource':
            allowed['resources'].add(('string', op['name'], op.get('qualifier', '')))
            if op['name'] == 'app_name' and not op.get('qualifier'):
                allowed['app'] = True
        else:
            allowed['methods'].add((r['class'], r['descriptor']))
    return allowed


def check_diff(spec, resolved, before_db, after_db):
    """Require the index to differ only in rows the spec targets, and require each target to change."""
    d = index.diff(before_db, after_db)
    allowed = allowed_changes(spec, resolved)
    con = index.connect(after_db)
    try:
        method_ids = {r[0]: (r[1], r[2]) for r in con.execute('SELECT id, class, descriptor FROM methods')}
    finally:
        con.close()
    for table, change in d.items():
        rows = change['removed'] + change['added']
        if table == 'meta':
            require(all(r[0] == 'source_digest' for r in rows), 'Index metadata changed')
        elif table == 'files':
            require(all(r[0] in allowed['files'] for r in rows), f'Unexpected file change: {rows}')
        elif table == 'resources':
            require(all((r[0], r[1], r[2]) in allowed['resources'] for r in rows), f'Unexpected resource change: {rows}')
        elif table == 'app':
            require(allowed['app'], 'Unexpected application change')
        elif table == 'methods':
            require(all((r[1], r[3]) in allowed['methods'] for r in rows), f'Unexpected method change: {rows}')
        elif table in ('instructions', 'refs'):
            require(all(method_ids.get(r[0]) in allowed['methods'] for r in rows), f'Unexpected {table} change')
        else:
            raise Rejected(f'Unexpected change in {table}')
    changed_files = {r[0] for c in [d.get('files', {'removed': [], 'added': []})] for r in c['removed'] + c['added']}
    require(changed_files == allowed['files'], f'Targets left unchanged: {sorted(allowed["files"] - changed_files)}')
    return d


def verify(spec, decoded, db, expected_manifest):
    """Postconditions on a decoded tree (e.g. after rebuild/re-decode)."""
    require(core.manifest(decoded) == expected_manifest, 'Manifest changed')
    con = index.connect(db)
    try:
        for op in spec['operations']:
            if op['op'] == 'set_string_resource':
                _, _, e = _string_resources(decoded, op['name'], op.get('qualifier', ''))
                require(e.text == op['value'] and len(e) == 0, f'Resource {op["name"]} postcondition failed')
            elif op['op'] == 'set_boolean_return':
                post = dict(op['target'])
                if 'shape' in post:
                    post['shape'] = f'const/4 0x{int(op["value"])}|return'
                t = resolve(con, post)
                require(t['shape'] == f'const/4 0x{int(op["value"])}|return', 'Boolean return postcondition failed')
            else:
                post = dict(op['target'])
                if post.get('uses_string') == op['expect']:
                    post['uses_string'] = op['value']
                t = resolve(con, post)
                used = con.execute("""SELECT COUNT(*) FROM refs r JOIN methods m ON m.id=r.method_id
                                      WHERE m.class=? AND m.descriptor=? AND r.kind='string' AND r.target=?""",
                                   (t['class'], t['descriptor'], op['value'])).fetchone()[0]
                require(used == op.get('count', 1), 'String literal postcondition failed')
    finally:
        con.close()


def run(spec, decoded, workdir):
    """Index, apply, re-index and check the diff invariant on a copy; returns evidence. Used by tests/CLI."""
    work = Path(workdir)
    tree = work / 'tree'
    shutil.copytree(decoded, tree)
    before = work / 'before.db'; after = work / 'after.db'
    index.build(tree, before)
    result = apply(spec, tree, before)
    index.build(tree, after)
    d = check_diff(spec, result['resolved'], before, after)
    verify(spec, tree, after, result['manifest'])
    return {'resolved': result['resolved'], 'changed_tables': sorted(d), 'tree': tree}


def main(argv=None):
    p = argparse.ArgumentParser(prog='python -m dexora.transform', description=__doc__)
    sub = p.add_subparsers(dest='cmd', required=True)
    v = sub.add_parser('validate'); v.add_argument('spec', type=Path)
    r = sub.add_parser('resolve'); r.add_argument('spec', type=Path); r.add_argument('decoded', type=Path)
    a = p.parse_args(argv)
    spec = load(a.spec)
    if a.cmd == 'validate':
        print(json.dumps({'status': 'VALID', 'operations': len(spec['operations'])}))
    else:
        with tempfile.TemporaryDirectory() as t:
            out = run(spec, a.decoded, t)
            print(json.dumps({'resolved': out['resolved'], 'changed_tables': out['changed_tables']}, indent=2))


if __name__ == '__main__':
    sys.exit(main())
