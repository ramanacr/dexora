"""Fail-closed transformations for the project-owned P0 fixture only."""
from pathlib import Path, PurePosixPath
import hashlib, re, stat, zipfile, xml.etree.ElementTree as ET

PACKAGE = 'com.dexora.fixture'
CLASS = 'Lcom/dexora/fixture/MainActivity;'
NS = '{http://schemas.android.com/apk/res/android}'
OLD_NAME = 'Dexora Fixture'
NEW_NAME = 'Dexora Verified'
METHOD = 'useLargeText()Z'
MAX_TOTAL = 64 * 1024 * 1024
MAX_ENTRIES = 4096

class Rejected(ValueError): pass

def require(condition, message):
    if not condition: raise Rejected(message)

def sha256(path):
    with Path(path).open('rb') as f: return hashlib.file_digest(f, 'sha256').hexdigest()

def inventory(apk):
    """Read metadata without extracting; reject unsafe archive structures."""
    with zipfile.ZipFile(apk) as z:
        items = z.infolist(); names = set(); folded = set(); total = 0
        require(len(items) <= MAX_ENTRIES, 'Too many archive entries')
        for i in items:
            n = i.filename; p = PurePosixPath(n)
            require(n and not n.startswith('/') and '\\' not in n and ':' not in n and '\x00' not in n and all(x not in ('', '.', '..') for x in n.rstrip('/').split('/')), 'Unsafe archive path')
            require(n.casefold() not in folded, 'Duplicate or case-colliding entry')
            require(not stat.S_ISLNK(i.external_attr >> 16), 'Symlink entry')
            require(not i.flag_bits & 1, 'Encrypted entry')
            names.add(n); folded.add(n.casefold()); total += i.file_size
            require(total <= MAX_TOTAL, 'Archive exceeds fixture size limit')
        require({'AndroidManifest.xml','classes.dex','resources.arsc'} <= names, 'Missing APK components')
        require(not any(n.startswith('lib/') or re.fullmatch(r'classes\d+\.dex',n) for n in names), 'Native or multidex APK outside P0')
        require(z.testzip() is None, 'Corrupt archive')
        return {'entries':len(items),'uncompressed_bytes':total,'sha256':sha256(apk)}

def manifest(root):
    p = Path(root)/'AndroidManifest.xml'; tree = ET.parse(p); m = tree.getroot()
    require(m.tag == 'manifest' and m.get('package') == PACKAGE, 'Unauthorized package')
    require(not any(e.tag.startswith('uses-permission') for e in m), 'P0 fixture must not request permissions')
    return ET.canonicalize(from_file=p, strip_text=True)

def target(root):
    matches = list(Path(root).glob('smali*/com/dexora/fixture/MainActivity.smali'))
    require(len(matches)==1, 'Expected exactly one fixture class')
    return matches[0]

def change_method(source, before, after, cls=CLASS, method=METHOD):
    require(before in (0,1) and after in (0,1), 'Boolean constants only')
    require(re.search(r'^\.class\s+[^\n]*\s'+re.escape(cls)+r'\s*$',source,re.M), 'Unexpected class descriptor')
    pattern = r'(?m)^\.method[^\n]*\s'+re.escape(method)+r'\s*\n([\s\S]*?)^\.end method\s*$'
    matches=list(re.finditer(pattern,source)); require(len(matches)==1,'Method missing or ambiguous')
    m=matches[0]; body=m.group(1)
    meaningful=[]
    for line in body.splitlines():
        s=line.split('#',1)[0].strip()
        if not s or re.fullmatch(r'\.(?:line\s+\d+|prologue|epilogue)',s): continue
        meaningful.append(s)
    require(len(meaningful)==3 and re.fullmatch(r'\.(?:registers|locals)\s+\d+',meaningful[0]),'Unexpected method body')
    op=re.fullmatch(r'const/4\s+(v\d+),\s+0x([01])',meaningful[1]); require(op is not None,'Unexpected opcode')
    require(int(op[2])==before and meaningful[2]=='return '+op[1],'Constant or return precondition failed')
    reg=re.escape(op[1]); pat=rf'(?m)^(\s*const/4\s+{reg},\s+0x){before}(?=\s*(?:#.*)?$)'
    updated,n=re.subn(pat,lambda x:x[1]+str(after),body); require(n==1,'Ambiguous instruction')
    return source[:m.start(1)]+updated+source[m.end(1):]

def resource_path(root):
    matches=[]
    for p in sorted((Path(root)/'res/values').glob('*.xml')):
        tree=ET.parse(p)
        for e in tree.getroot():
            if e.tag=='string' and e.get('name')=='app_name': matches.append((p,tree,e))
    require(len(matches)==1,'Resource missing or ambiguous')
    return matches[0]

def apply(root, *, apply_patch=True):
    """Prepare all preconditions before writing. Caller uses disposable workspace."""
    canonical=manifest(root); smali=target(root); source=smali.read_text(encoding='utf-8')
    path,tree,element=resource_path(root)
    require(element.text==OLD_NAME and len(element)==0,'Unexpected branding resource')
    changed=change_method(source,0,1)
    if apply_patch:
        smali.write_text(changed,encoding='utf-8'); element.text=NEW_NAME
        tree.write(path,encoding='utf-8',xml_declaration=True)
    return canonical

def verify(root, expected_manifest, patched):
    require(manifest(root)==expected_manifest,'Manifest changed')
    source=target(root).read_text(encoding='utf-8')
    value=int(patched); change_method(source,value,value)
    _,_,e=resource_path(root)
    require(e.text==(NEW_NAME if patched else OLD_NAME) and len(e)==0,'Branding verification failed')

def content_snapshot(root):
    """Exact decoded smali and canonical resource XML snapshot; not whole-APK equivalence."""
    base=Path(root); result={}
    for folder in sorted(base.glob('smali*')):
        for p in sorted(folder.rglob('*.smali')):
            result[p.relative_to(base).as_posix()]=hashlib.sha256(p.read_text(encoding='utf-8').encode()).hexdigest()
    for p in sorted((base/'res').rglob('*')):
        if not p.is_file(): continue
        data=ET.canonicalize(from_file=p, strip_text=True).encode() if p.suffix=='.xml' else p.read_bytes()
        result[p.relative_to(base).as_posix()]=hashlib.sha256(data).hexdigest()
    return result
