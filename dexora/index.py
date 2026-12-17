"""P1: deterministic SQLite application-intelligence index of an Apktool-decoded tree.

Reads text files only; never executes tools on, or extracts archives from, the input.
Scope: the project-owned fixture. Not a security boundary for hostile inputs.
"""
from pathlib import Path
import argparse, hashlib, json, os, re, sqlite3, sys, tempfile
import xml.etree.ElementTree as ET

SCHEMA_VERSION = 2
MAX_FILES = 20000
MAX_FILE_BYTES = 8 * 1024 * 1024
ANDROID = '{http://schemas.android.com/apk/res/android}'
VALUE_TYPES = {'string', 'bool', 'integer', 'color', 'dimen', 'item', 'fraction'}
COMPONENT_TAGS = {'activity', 'activity-alias', 'service', 'receiver', 'provider'}

SCHEMA = """
CREATE TABLE meta(key TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE TABLE files(path TEXT PRIMARY KEY, kind TEXT NOT NULL, sha256 TEXT NOT NULL, size INTEGER NOT NULL);
CREATE TABLE app(package TEXT NOT NULL, version_code TEXT, version_name TEXT, min_sdk TEXT, target_sdk TEXT, label TEXT);
CREATE TABLE components(name TEXT PRIMARY KEY, kind TEXT NOT NULL, exported TEXT, enabled TEXT);
CREATE TABLE intent_filters(component TEXT NOT NULL, kind TEXT NOT NULL, value TEXT NOT NULL);
CREATE TABLE permissions(name TEXT NOT NULL, kind TEXT NOT NULL, PRIMARY KEY(name, kind));
CREATE TABLE resources(type TEXT NOT NULL, name TEXT NOT NULL, qualifier TEXT NOT NULL, id INTEGER, value TEXT, file TEXT NOT NULL,
  PRIMARY KEY(type, name, qualifier));
CREATE TABLE xml_refs(file TEXT NOT NULL, element TEXT NOT NULL, attribute TEXT NOT NULL, target TEXT NOT NULL);
CREATE TABLE classes(descriptor TEXT PRIMARY KEY, access TEXT NOT NULL, super TEXT, source TEXT, file TEXT NOT NULL);
CREATE TABLE interfaces(class TEXT NOT NULL, interface TEXT NOT NULL);
CREATE TABLE fields(class TEXT NOT NULL, name TEXT NOT NULL, type TEXT NOT NULL, access TEXT NOT NULL, initial TEXT,
  PRIMARY KEY(class, name));
CREATE TABLE methods(id INTEGER PRIMARY KEY, class TEXT NOT NULL, name TEXT NOT NULL, descriptor TEXT NOT NULL, access TEXT NOT NULL,
  returns TEXT NOT NULL, registers INTEGER, instruction_count INTEGER NOT NULL, shape TEXT NOT NULL, body_sha256 TEXT NOT NULL,
  UNIQUE(class, name, descriptor));
CREATE TABLE instructions(method_id INTEGER NOT NULL, idx INTEGER NOT NULL, opcode TEXT NOT NULL, operands TEXT NOT NULL,
  PRIMARY KEY(method_id, idx));
CREATE TABLE refs(method_id INTEGER NOT NULL, idx INTEGER NOT NULL, kind TEXT NOT NULL, target TEXT NOT NULL);
CREATE INDEX refs_target ON refs(kind, target);
CREATE INDEX refs_method ON refs(method_id, idx);
CREATE INDEX resources_id ON resources(id);
"""


class IndexError_(ValueError):
    """Input outside the indexer's accepted shape. Fail closed."""


def _require(cond, msg):
    if not cond:
        raise IndexError_(msg)


def _files(root, max_files=MAX_FILES, max_file_bytes=MAX_FILE_BYTES):
    out = []
    for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
        dirnames.sort()
        base = Path(dirpath)
        for d in dirnames:
            _require(not (base / d).is_symlink(), f'Symlinked directory: {(base / d).relative_to(root)}')
        for name in sorted(filenames):
            p = base / name
            rel = p.relative_to(root).as_posix()
            _require(not p.is_symlink(), f'Symlinked file: {rel}')
            if rel.startswith(('original/', 'build/', 'dist/')):
                continue
            _require(p.stat().st_size <= max_file_bytes, f'Oversized file: {rel}')
            out.append((rel, p))
            _require(len(out) <= max_files, 'Too many files')
    return out


def _kind(rel):
    if rel == 'AndroidManifest.xml': return 'manifest'
    if rel == 'apktool.yml': return 'apktool'
    if rel.startswith('smali') and rel.endswith('.smali'): return 'smali'
    if rel.startswith('res/'): return 'resource'
    return 'other'


def _apktool_yml(text):
    """Pick the few scalar keys we need from apktool.yml without a YAML dependency."""
    found = {}
    for line in text.splitlines():
        m = re.fullmatch(r"\s*(minSdkVersion|targetSdkVersion|versionCode|versionName):\s*'?([^'\s]*)'?\s*", line)
        if m:
            found[m[1]] = m[2]
    return found


# ---------------------------------------------------------------- smali
_METHOD = re.compile(r'^\.method\s+(.*?)\s*(\S+)\((.*?)\)(\S+)\s*$')
_FIELD = re.compile(r'^\.field\s+(.*?)\s*([^\s:]+):(\S+)(?:\s*=\s*(.*))?$')
_MEMBER = re.compile(r'(L[^;\s]+;|\[+L[^;\s]+;|\[+[ZBSCIJFD])->([^\s(:]+)(\([^)]*\)\S+|:\S+)')
_TYPE = re.compile(r'(?<![\w/$>-])(\[*L[^;\s]+;)')
_STRING = re.compile(r'"((?:[^"\\]|\\.)*)"')
_RES_ID = re.compile(r'\b0x(7f[0-9a-f]{6})\b')


_LONE_SURROGATE = re.compile('[\ud800-\udfff]')


def _unescape(s):
    u = s.encode('latin-1', 'backslashreplace').decode('unicode_escape')
    # Smali writes non-BMP characters as UTF-16 escape pairs: join them. An unpaired surrogate (valid in DEX,
    # not in UTF-8) is kept as its escape text, so every string stays storable and distinct.
    u = u.encode('utf-16-le', 'surrogatepass').decode('utf-16-le', 'surrogatepass')
    return _LONE_SURROGATE.sub(lambda m: f'\\u{ord(m.group()):04x}', u)


def parse_smali(text):
    """Return class record, fields and methods. Rejects files without exactly one .class."""
    lines = text.splitlines()
    cls = {'access': '', 'super': None, 'source': None, 'interfaces': [], 'descriptor': None}
    fields, methods, current, block = [], [], None, None
    for raw in lines:
        line = raw.strip()
        if current is not None:
            if line == '.end method':
                _require(block is None, 'Unterminated block in method')
                methods.append(current); current = None
                continue
            code = '' if line.startswith('#') else (line if '"' in line else re.sub(r'\s+#.*$', '', line))
            if block:
                if code == block:
                    block = None
                continue
            if not code or code.startswith(':'):
                continue
            op, _, operands = code.partition(' ')
            if op == '.annotation':
                block = '.end annotation'
                continue
            if op in ('.array-data', '.packed-switch', '.sparse-switch'):
                block = '.end ' + op[1:]
                current['body'].append((op, ''))
                continue
            if op in ('.registers', '.locals'):
                current['registers'] = int(operands); continue
            if op.startswith('.'):
                continue  # .line, .prologue, .end local, .restart local, .end param, .catch handled as metadata
            current['body'].append((op, operands.strip()))
            continue
        if line.startswith('.class '):
            _require(cls['descriptor'] is None, 'Multiple .class directives')
            parts = line.split()
            cls['descriptor'] = parts[-1]; cls['access'] = ' '.join(parts[1:-1])
        elif line.startswith('.super '):
            cls['super'] = line.split()[1]
        elif line.startswith('.source '):
            m = _STRING.search(line); cls['source'] = m[1] if m else None
        elif line.startswith('.implements '):
            cls['interfaces'].append(line.split()[1])
        elif line.startswith('.field '):
            m = _FIELD.match(line); _require(m is not None, f'Unparsed field: {line}')
            fields.append({'access': m[1], 'name': m[2], 'type': m[3], 'initial': m[4]})
        elif line.startswith('.method '):
            m = _METHOD.match(line); _require(m is not None, f'Unparsed method: {line}')
            current = {'access': m[1], 'name': m[2], 'descriptor': f'{m[2]}({m[3]}){m[4]}', 'returns': m[4],
                       'registers': None, 'body': []}
    _require(current is None, 'Unterminated method')
    _require(cls['descriptor'] is not None and re.fullmatch(r'L[^;\s]+;', cls['descriptor']), 'Missing class descriptor')
    return cls, fields, methods


def shape(body):
    """Register-independent opcode shape, e.g. 'const/4 #0|return'. Used for semantic matching."""
    parts = []
    for op, operands in body:
        if op.startswith('const') and not op.startswith(('const-string', 'const-class')):
            lit = operands.split(',')[-1].strip()
            parts.append(f'{op} {lit}')
        else:
            parts.append(op)
    return '|'.join(parts)


def _refs(op, operands):
    found = []
    if op.startswith('const-string'):
        m = _STRING.search(operands)
        if m: found.append(('string', _unescape(m[1])))
    member = _MEMBER.search(operands)
    if member:
        kind = 'invoke' if op.startswith('invoke') else 'field'
        found.append((kind, f'{member[1]}->{member[2]}{member[3]}'))
    elif op in ('new-instance', 'check-cast', 'instance-of', 'const-class', 'new-array', 'filled-new-array',
                'filled-new-array/range'):
        for t in _TYPE.findall(operands):
            found.append(('type', t))
    if op.startswith('const') and not op.startswith(('const-string', 'const-class')):
        r = _RES_ID.search(operands)
        if r: found.append(('resource_id', '0x' + r[1]))
    return found


# ---------------------------------------------------------------- resources / manifest
def _qualifier(rel):
    folder = rel.split('/')[1]
    return folder.split('-', 1)[1] if '-' in folder else ''


def _xml(path, rel):
    data = Path(path).read_bytes()
    _require(b'<!DOCTYPE' not in data and b'<!ENTITY' not in data, f'DTD/entity declarations rejected: {rel}')
    try:
        return ET.fromstring(data)
    except ET.ParseError as e:
        raise IndexError_(f'Malformed XML: {rel}: {e}') from None


def _value_text(el):
    return ''.join(el.itertext()) if len(el) else (el.text or '')


def _collect_xml_refs(root_el, rel, sink):
    for el in root_el.iter():
        for attr, val in el.attrib.items():
            if isinstance(val, str) and re.fullmatch(r'@(?:\+)?(?:[\w.]+:)?[\w-]+/[\w.$-]+', val):
                sink.append((rel, el.tag, attr.replace(ANDROID, 'android:'), val))
        if el.text and re.fullmatch(r'\s*@(?:[\w.]+:)?[\w-]+/[\w.$-]+\s*', el.text):
            sink.append((rel, el.tag, '#text', el.text.strip()))


def _manifest(root_el):
    pkg = root_el.get('package')
    _require(root_el.tag == 'manifest' and pkg, 'Manifest without package')
    def fq(name):
        return pkg + name if name.startswith('.') else (name if '.' in name else f'{pkg}.{name}')
    app = root_el.find('application')
    comps, filters, perms = [], [], []
    for el in root_el:
        if el.tag in ('uses-permission', 'uses-permission-sdk-23'):
            perms.append((el.get(ANDROID + 'name'), 'uses'))
        elif el.tag == 'permission':
            perms.append((el.get(ANDROID + 'name'), 'declared'))
    if app is not None:
        for el in app:
            if el.tag in COMPONENT_TAGS:
                name = fq(el.get(ANDROID + 'name') or '')
                comps.append((name, el.tag, el.get(ANDROID + 'exported'), el.get(ANDROID + 'enabled')))
                for f in el.findall('intent-filter'):
                    for child in f:
                        filters.append((name, child.tag, child.get(ANDROID + 'name') or child.get(ANDROID + 'scheme') or ''))
    label = app.get(ANDROID + 'label') if app is not None else None
    return pkg, label, comps, filters, perms


# ---------------------------------------------------------------- build
def build(decoded, db_path, *, max_files=MAX_FILES, max_file_bytes=MAX_FILE_BYTES):
    """Build the index atomically. Returns the canonical digest."""
    root = Path(decoded).resolve()
    _require((root / 'AndroidManifest.xml').is_file(), 'Not an Apktool-decoded tree: AndroidManifest.xml missing')
    db_path = Path(db_path)
    _require(not db_path.exists(), f'Refusing to overwrite {db_path}')
    files = _files(root, max_files, max_file_bytes)
    rows = {k: [] for k in ('files', 'components', 'intent_filters', 'permissions', 'resources', 'xml_refs',
                            'classes', 'interfaces', 'fields')}
    methods_all = []
    public_ids = {}
    yml = {}
    app_row = None
    for rel, p in files:
        data = p.read_bytes()
        kind = _kind(rel)
        if kind == 'apktool':
            # Hash only the indexed keys: apktool.yml also records the input file name and packaging hints.
            yml = _apktool_yml(data.decode('utf-8'))
            data = json.dumps(yml, sort_keys=True).encode()
        rows['files'].append((rel, kind, hashlib.sha256(data).hexdigest(), len(data)))
        if kind == 'apktool':
            pass
        elif kind == 'manifest':
            el = _xml(p, rel)
            pkg, label, comps, filters, perms = _manifest(el)
            app_row = [pkg, label]
            rows['components'] += comps; rows['intent_filters'] += filters; rows['permissions'] += perms
            _collect_xml_refs(el, rel, rows['xml_refs'])
        elif kind == 'smali':
            cls, fields, methods = parse_smali(data.decode('utf-8'))
            rows['classes'].append((cls['descriptor'], cls['access'], cls['super'], cls['source'], rel))
            rows['interfaces'] += [(cls['descriptor'], i) for i in cls['interfaces']]
            rows['fields'] += [(cls['descriptor'], f['name'], f['type'], f['access'], f['initial']) for f in fields]
            for m in methods:
                methods_all.append((cls['descriptor'], m))
        elif kind == 'resource' and rel.endswith('.xml'):
            el = _xml(p, rel)
            folder = rel.split('/')[1]
            if folder.startswith('values'):
                qual = _qualifier(rel)
                if rel.endswith('/public.xml'):
                    for e in el:
                        if e.tag == 'public':
                            public_ids[(e.get('type'), e.get('name'))] = int(e.get('id'), 16)
                    continue
                for e in el:
                    rtype = e.get('type') if e.tag == 'item' and e.get('type') else e.tag
                    if e.tag in VALUE_TYPES or e.tag in ('style', 'array', 'string-array', 'integer-array', 'plurals', 'attr', 'declare-styleable'):
                        value = _value_text(e) if e.tag in VALUE_TYPES else None
                        rows['resources'].append([rtype.replace('string-array', 'array').replace('integer-array', 'array'),
                                                  e.get('name'), qual, None, value, rel])
                _collect_xml_refs(el, rel, rows['xml_refs'])
            else:
                rtype = folder.split('-', 1)[0]
                rows['resources'].append([rtype, Path(rel).stem, _qualifier(rel), None, rel, rel])
                _collect_xml_refs(el, rel, rows['xml_refs'])
        elif kind == 'resource':
            folder = rel.split('/')[1]
            rows['resources'].append([folder.split('-', 1)[0], Path(rel).name.split('.', 1)[0], _qualifier(rel), None, rel, rel])
    _require(app_row is not None, 'Manifest not indexed')
    for r in rows['resources']:
        r[3] = public_ids.get((r[0], r[1]))
    names = [(r[0], r[1], r[2]) for r in rows['resources']]
    _require(len(names) == len(set(names)), 'Duplicate resource definition')
    label = app_row[1]
    resolved_label = label
    if label and label.startswith('@string/'):
        vals = [r[4] for r in rows['resources'] if r[0] == 'string' and r[1] == label[8:] and r[2] == '']
        resolved_label = vals[0] if len(vals) == 1 else label

    tmp_dir = tempfile.mkdtemp(prefix='dexora-index-', dir=db_path.parent if db_path.parent.exists() else None)
    tmp = Path(tmp_dir) / 'index.db'
    con = sqlite3.connect(tmp)
    try:
        con.executescript(SCHEMA)
        meta = {'schema_version': str(SCHEMA_VERSION), 'tool': 'dexora.index',
                'source_digest': hashlib.sha256(json.dumps(sorted((r[0], r[2]) for r in rows['files'])).encode()).hexdigest()}
        con.executemany('INSERT INTO meta VALUES (?,?)', sorted(meta.items()))
        con.executemany('INSERT INTO files VALUES (?,?,?,?)', sorted(rows['files']))
        con.execute('INSERT INTO app VALUES (?,?,?,?,?,?)', (app_row[0], yml.get('versionCode'), yml.get('versionName'),
                                                             yml.get('minSdkVersion'), yml.get('targetSdkVersion'), resolved_label))
        con.executemany('INSERT INTO components VALUES (?,?,?,?)', sorted(rows['components']))
        con.executemany('INSERT INTO intent_filters VALUES (?,?,?)', sorted(rows['intent_filters']))
        con.executemany('INSERT INTO permissions VALUES (?,?)', sorted(set(rows['permissions'])))
        con.executemany('INSERT INTO resources VALUES (?,?,?,?,?,?)', sorted(map(tuple, rows['resources']), key=lambda r: (r[0], r[1], r[2])))
        con.executemany('INSERT INTO xml_refs VALUES (?,?,?,?)', sorted(rows['xml_refs']))
        con.executemany('INSERT INTO classes VALUES (?,?,?,?,?)', sorted(rows['classes']))
        con.executemany('INSERT INTO interfaces VALUES (?,?)', sorted(rows['interfaces']))
        con.executemany('INSERT INTO fields VALUES (?,?,?,?,?)', sorted(rows['fields']))
        id_by_res = {}
        for r in rows['resources']:
            if r[3] is not None:
                id_by_res.setdefault('0x%08x' % r[3], f'@{r[0]}/{r[1]}')
        _insert_code(con, methods_all, id_by_res)
        con.commit()
    finally:
        con.close()
    os.replace(tmp, db_path)
    os.rmdir(tmp_dir)
    return digest(db_path)


def _insert_code(con, methods_all, id_by_res):
    mid = 0
    for cls, m in sorted(methods_all, key=lambda x: (x[0], x[1]['name'], x[1]['descriptor'])):
        mid += 1
        body = m['body']
        body_hash = hashlib.sha256('\n'.join(f'{o} {a}' for o, a in body).encode()).hexdigest()
        con.execute('INSERT INTO methods VALUES (?,?,?,?,?,?,?,?,?,?)', (mid, cls, m['name'], m['descriptor'], m['access'],
                                                                         m['returns'], m['registers'], len(body), shape(body), body_hash))
        con.executemany('INSERT INTO instructions VALUES (?,?,?,?)', [(mid, i, o, a) for i, (o, a) in enumerate(body)])
        for i, (o, a) in enumerate(body):
            for kind, target in _refs(o, a):
                con.execute('INSERT INTO refs VALUES (?,?,?,?)', (mid, i, kind, target))
                if kind == 'resource_id' and target in id_by_res:
                    con.execute('INSERT INTO refs VALUES (?,?,?,?)', (mid, i, 'resource', id_by_res[target]))


def build_dex(smali_root, db_path, *, max_files=MAX_FILES, max_file_bytes=MAX_FILE_BYTES):
    """Index baksmali output only (one directory per DEX, e.g. classes/, classes2/). No manifest, resources or
    Apktool: used for third-party code built from source (P7). Returns the canonical digest."""
    root = Path(smali_root).resolve()
    _require(root.is_dir(), f'Not a directory: {root}')
    db_path = Path(db_path)
    _require(not db_path.exists(), f'Refusing to overwrite {db_path}')
    files, classes, interfaces, fields, methods_all, seen = [], [], [], [], [], set()
    for rel, p in _files(root, max_files, max_file_bytes):
        if not rel.endswith('.smali'):
            continue
        data = p.read_bytes()
        files.append((rel, 'smali', hashlib.sha256(data).hexdigest(), len(data)))
        cls, fs, ms = parse_smali(data.decode('utf-8'))
        _require(cls['descriptor'] not in seen, f"Class defined more than once: {cls['descriptor']}")
        seen.add(cls['descriptor'])
        classes.append((cls['descriptor'], cls['access'], cls['super'], cls['source'], rel))
        interfaces += [(cls['descriptor'], i) for i in cls['interfaces']]
        fields += [(cls['descriptor'], f['name'], f['type'], f['access'], f['initial']) for f in fs]
        methods_all += [(cls['descriptor'], m) for m in ms]
    _require(files, 'No smali files found')
    tmp_dir = tempfile.mkdtemp(prefix='dexora-index-', dir=db_path.parent if db_path.parent.exists() else None)
    tmp = Path(tmp_dir) / 'index.db'
    con = sqlite3.connect(tmp)
    try:
        con.executescript(SCHEMA)
        meta = {'schema_version': str(SCHEMA_VERSION), 'tool': 'dexora.index', 'kind': 'dex',
                'source_digest': hashlib.sha256(json.dumps(sorted((r[0], r[2]) for r in files)).encode()).hexdigest()}
        con.executemany('INSERT INTO meta VALUES (?,?)', sorted(meta.items()))
        con.executemany('INSERT INTO files VALUES (?,?,?,?)', sorted(files))
        con.execute('INSERT INTO app VALUES (?,?,?,?,?,?)', ('<dex>', None, None, None, None, None))
        con.executemany('INSERT INTO classes VALUES (?,?,?,?,?)', sorted(classes))
        con.executemany('INSERT INTO interfaces VALUES (?,?)', sorted(interfaces))
        con.executemany('INSERT INTO fields VALUES (?,?,?,?,?)', sorted(fields))
        _insert_code(con, methods_all, {})
        con.commit()
    finally:
        con.close()
    os.replace(tmp, db_path)
    os.rmdir(tmp_dir)
    return digest(db_path)


def connect(db_path):
    """Read-only connection; schema version must match."""
    uri = Path(db_path).resolve().as_uri() + '?mode=ro'
    con = sqlite3.connect(uri, uri=True)
    try:
        version = con.execute("SELECT value FROM meta WHERE key='schema_version'").fetchone()
        _require(version and version[0] == str(SCHEMA_VERSION), 'Unsupported index schema version')
    except BaseException:
        con.close()
        raise
    return con


def digest(db_path):
    """Canonical content digest: table rows in primary-key/sorted order, independent of SQLite file layout."""
    con = connect(db_path)
    h = hashlib.sha256()
    try:
        tables = [r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")]
        for t in tables:
            h.update(f'#{t}\n'.encode())
            for row in sorted(con.execute(f'SELECT * FROM "{t}"').fetchall(), key=repr):
                h.update((json.dumps(row) + '\n').encode())
    finally:
        con.close()
    return h.hexdigest()


def diff(db_a, db_b):
    """Row-level difference per table: {table: {'removed': [...], 'added': [...]}}; unchanged tables omitted."""
    a, b = connect(db_a), connect(db_b)
    try:
        tables = [r[0] for r in a.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")]
        out = {}
        for t in tables:
            ra = {json.dumps(r) for r in a.execute(f'SELECT * FROM "{t}"')}
            rb = {json.dumps(r) for r in b.execute(f'SELECT * FROM "{t}"')}
            if ra != rb:
                out[t] = {'removed': sorted(json.loads(x) for x in ra - rb), 'added': sorted(json.loads(x) for x in rb - ra)}
        return out
    finally:
        a.close(); b.close()


# ---------------------------------------------------------------- queries
def string_usages(con, text):
    """Methods that load the exact string literal."""
    return con.execute("""SELECT m.class, m.descriptor FROM refs r JOIN methods m ON m.id=r.method_id
                          WHERE r.kind='string' AND r.target=? ORDER BY 1,2""", (text,)).fetchall()


def resource_usages(con, rtype, name):
    """Code and XML references to a resource."""
    ref = f'@{rtype}/{name}'
    code = con.execute("""SELECT m.class, m.descriptor FROM refs r JOIN methods m ON m.id=r.method_id
                          WHERE r.kind='resource' AND r.target=? ORDER BY 1,2""", (ref,)).fetchall()
    xml = con.execute('SELECT file, element, attribute FROM xml_refs WHERE target=? ORDER BY 1,2,3', (ref,)).fetchall()
    return {'code': code, 'xml': xml}


def callers(con, member):
    """Methods invoking 'Lcls;->name(args)ret'."""
    return con.execute("""SELECT m.class, m.descriptor FROM refs r JOIN methods m ON m.id=r.method_id
                          WHERE r.kind='invoke' AND r.target=? ORDER BY 1,2""", (member,)).fetchall()


def methods_by_shape(con, returns, shape_):
    return con.execute('SELECT class, descriptor FROM methods WHERE returns=? AND shape=? ORDER BY 1,2', (returns, shape_)).fetchall()


FIXTURE_CLASS = 'Lcom/dexora/fixture/MainActivity;'


def fixture_facts(con):
    """Facts the P0 fixture must expose through the index; compared exactly by the pipeline."""
    target = FIXTURE_CLASS + '->useLargeText()Z'
    shapes = [r[0] for r in con.execute('SELECT shape FROM methods WHERE class=? AND descriptor=?', (FIXTURE_CLASS, 'useLargeText()Z'))]
    return {
        'package': summary(con)['package'],
        'label': summary(con)['label'],
        'permissions': con.execute('SELECT COUNT(*) FROM permissions').fetchone()[0],
        'use_large_text_shape': shapes,
        'use_large_text_callers': [list(r) for r in callers(con, target)],
        'mode_large_users': [list(r) for r in string_usages(con, 'MODE: LARGE')],
        'unchanged_users': [list(r) for r in string_usages(con, 'UNCHANGED: READY')],
        'app_name_xml_refs': [list(r) for r in resource_usages(con, 'string', 'app_name')['xml']],
    }


def expected_fixture_facts(patched):
    on_create = [[FIXTURE_CLASS, 'onCreate(Landroid/os/Bundle;)V']]
    return {
        'package': 'com.dexora.fixture', 'label': 'Dexora Verified' if patched else 'Dexora Fixture', 'permissions': 0,
        'use_large_text_shape': ['const/4 0x1|return' if patched else 'const/4 0x0|return'],
        'use_large_text_callers': on_create, 'mode_large_users': on_create, 'unchanged_users': on_create,
        'app_name_xml_refs': [['AndroidManifest.xml', 'application', 'android:label']],
    }


def copy_text_tree(decoded, dest):
    """Copy only the decoded text needed for review/indexing (no original/ binaries, no build/)."""
    import shutil
    src = Path(decoded); dest = Path(dest)
    for rel, p in _files(src.resolve()):
        top = rel.split('/', 1)[0]
        if rel in ('AndroidManifest.xml', 'apktool.yml') or top == 'res' or top.startswith('smali'):
            (dest / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(p, dest / rel)


def summary(con):
    app = con.execute('SELECT package, version_code, version_name, min_sdk, target_sdk, label FROM app').fetchone()
    counts = {t: con.execute(f'SELECT COUNT(*) FROM "{t}"').fetchone()[0]
              for t in ('files', 'components', 'permissions', 'resources', 'classes', 'methods', 'refs')}
    return {'package': app[0], 'version_code': app[1], 'version_name': app[2], 'min_sdk': app[3], 'target_sdk': app[4],
            'label': app[5], 'counts': counts}


def main(argv=None):
    p = argparse.ArgumentParser(prog='python -m dexora.index', description=__doc__)
    sub = p.add_subparsers(dest='cmd', required=True)
    b = sub.add_parser('build'); b.add_argument('decoded', type=Path); b.add_argument('db', type=Path)
    s = sub.add_parser('summary'); s.add_argument('db', type=Path)
    q = sub.add_parser('query', help='Read-only SQL'); q.add_argument('db', type=Path); q.add_argument('sql')
    a = p.parse_args(argv)
    if a.cmd == 'build':
        print(json.dumps({'db': str(a.db), 'digest': build(a.decoded, a.db)}))
    elif a.cmd == 'summary':
        con = connect(a.db); print(json.dumps(summary(con), indent=2)); con.close()
    else:
        con = connect(a.db)
        try:
            for row in con.execute(a.sql):
                print(json.dumps(row))
        finally:
            con.close()


if __name__ == '__main__':
    sys.exit(main())
