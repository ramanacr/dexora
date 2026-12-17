"""Parser for R8/ProGuard `mapping.txt` (map version 2.x), used only to derive benchmark ground truth.

Each method line maps an original method to its obfuscated name. Consecutive lines that share a minified line
range and obfuscated name form an inline stack: every frame but the last was inlined into the last one.
Metadata comments (`# {...}`) mark the preceding class or method as synthesized/outlined or give its residual
(post-optimisation) signature. Fields are ignored.
"""
from dataclasses import dataclass
import json, re

PRIMS = {'void': 'V', 'boolean': 'Z', 'byte': 'B', 'char': 'C', 'short': 'S', 'int': 'I', 'long': 'J',
         'float': 'F', 'double': 'D'}
_CLASS = re.compile(r'^(\S+) -> (\S+):$')
_METHOD = re.compile(r'^\s+(?:(\d+):(\d+):)?(\S+) ([^\s(]+)\(([^)]*)\)(?::\d+(?::\d+)?)? -> (\S+)$')


@dataclass
class MethodMap:
    orig_class: str
    orig_name: str
    orig_desc: str
    obf_class: str
    obf_name: str
    inlined: bool = False
    synthesized: bool = False
    residual: str | None = None  # obfuscated descriptor from residualsignature metadata, if given


@dataclass
class Mapping:
    classes: dict
    methods: list


def type_desc(t):
    dims = 0
    while t.endswith('[]'):
        dims += 1; t = t[:-2]
    return '[' * dims + (PRIMS[t] if t in PRIMS else 'L' + t.replace('.', '/') + ';')


def java_to_desc(ret, params):
    return '(' + ''.join(type_desc(p) for p in params) + ')' + type_desc(ret)


def parse(text):
    classes, groups = {}, []
    cls = obf = None
    cls_synth = False
    group, group_key = [], None
    last = None  # last class header ('class') or MethodMap that metadata attaches to

    def flush():
        nonlocal group, group_key
        if group:
            groups.append(group)
        group, group_key = [], None

    for raw in text.splitlines():
        if not raw.strip():
            continue
        s = raw.strip()
        if s.startswith('#'):
            body = s[1:].strip()
            if not body.startswith('{'):
                continue
            try:
                meta = json.loads(body)
            except ValueError:
                continue
            mid = meta.get('id', '')
            if mid in ('com.android.tools.r8.synthesized', 'com.android.tools.r8.outline'):
                if last == 'class':
                    cls_synth = True
                elif isinstance(last, MethodMap):
                    last.synthesized = True
            elif mid == 'com.android.tools.r8.residualsignature' and isinstance(last, MethodMap):
                last.residual = meta.get('signature')
            continue
        m = _CLASS.match(raw)
        if m and not raw[0].isspace():
            flush()
            cls, obf = m[1], m[2]
            classes[cls] = obf
            cls_synth = False; last = 'class'
            continue
        m = _METHOD.match(raw)
        if not m or cls is None:
            continue  # field or unknown line
        start, end, ret, name, params, oname = m.groups()
        oc = cls
        if '.' in name:
            oc, name = name.rsplit('.', 1)
        mm = MethodMap(oc, name, java_to_desc(ret, [p for p in params.split(',') if p]), obf, oname,
                       synthesized=cls_synth)
        key = (start, end, oname) if start is not None else None
        if key is None or key != group_key:
            flush()
        group.append(mm); group_key = key
        if key is None:
            flush()
        last = mm
    flush()
    # R8 class merging moves a method under a synthesized wrapper frame of the same name and descriptor (original
    # line 0); the metadata marks only the wrapper's first line. Collapse it: the frame beneath is the real method.
    # The wrapper's class is an obfuscated name (not a declared original class) and its descriptor may use merged
    # types, so it is matched by name; the real method inherits the wrapper's residual signature.
    ident = lambda m: (m.orig_class, m.orig_name, m.orig_desc)
    wrappers = {ident(m) for g in groups for m in g if m.synthesized and m.orig_class not in classes}
    residual = {ident(m): m.residual for g in groups for m in g if m.residual}
    methods = []
    for g in groups:
        if len(g) >= 2 and ident(g[-1]) in wrappers and g[-2].orig_name == g[-1].orig_name:
            if g[-2].residual is None and ident(g[-1]) in residual:
                residual.setdefault(ident(g[-2]), residual[ident(g[-1])])
            g = g[:-1]
        for i, m in enumerate(g):
            m.inlined = i < len(g) - 1
            methods.append(m)
    for m in methods:  # one method spans several line-range groups; the residual is given on one of them
        if m.residual is None and not m.inlined:
            m.residual = residual.get(ident(m))
    return Mapping(classes, methods)


def _obf_type(mp, desc):
    def sub(m):
        return 'L' + mp.classes.get(m[1].replace('/', '.'), m[1].replace('/', '.')).replace('.', '/') + ';'
    return re.sub(r'L([^;]+);', sub, desc)


def obf_member(mp, x):
    """Obfuscated smali member of a mapped (non-inlined) method, e.g. `La/a;->b(La/c;)Z`."""
    desc = x.residual or _obf_type(mp, x.orig_desc)
    return f"L{x.obf_class.replace('.', '/')};->{x.obf_name}{desc}"
