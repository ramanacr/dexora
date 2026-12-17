"""(original dotted class, method name) pairs declared in a Java/Kotlin source tree, for the `deleted` rule.

A method is labelled `deleted` only if its class + name is absent from v2's mapping *and* from this set, so the
scan deliberately over-approximates presence: every class gets `<init>`/`<clinit>`, Kotlin classes get their
generated members, properties give their accessors, companion methods are also credited to the outer class
(`@JvmStatic`), and methods in anonymous or local classes are credited to the enclosing class. A false positive
here can only turn a `deleted` case into `no_truth`, never the other way round.
"""
from pathlib import Path
import json, re

_STRIP = re.compile(r'//[^\n]*|/\*.*?\*/|"""(?:.|\n)*?"""|"(?:\\.|[^"\\\n])*"|\'(?:\\.|[^\'\\\n])*\'', re.S)
_PKG = re.compile(r'^\s*package\s+([\w.]+)', re.M)
_CLS = (r'(?P<dot>\.\s*)?\b(?:(?P<comp>companion)\s+)?(?:enum\s+class|annotation\s+class|data\s+class|sealed\s+class|'
        r'inner\s+class|value\s+class|sealed\s+interface|fun\s+interface|class|interface|enum|record|object)\b'
        r'(?:\s+(?P<cname>\w+))?')
_JAVA = re.compile(r'(?P<open>\{)|(?P<close>\})|' + _CLS +
                   r'|(?P<jtype>[\w.$]+(?:<[^;{}()=]*>)?(?:\[\])*)\s+(?P<jname>\w+)\s*\(')
_KOTLIN = re.compile(r'(?P<open>\{)|(?P<close>\})|' + _CLS +
                     r'|\bfun\s+(?:<[^>]*>\s*)?(?:[\w.<>?, *]+\.)?(?P<fname>`?\w+`?)\s*\('
                     r'|\b(?:val|var)\s+(?:<[^>]*>\s*)?(?:[\w.<>?, *]+\.)?(?P<pname>\w+)')
_NOT_TYPES = {'return', 'new', 'throw', 'else', 'case', 'yield', 'await', 'assert', 'package', 'import', 'goto'}
_NOT_NAMES = {'if', 'for', 'while', 'switch', 'catch', 'synchronized', 'try', 'return', 'super', 'this'}
_KT_GENERATED = ('equals', 'hashCode', 'toString', 'copy', 'values', 'valueOf', 'getEntries', 'invoke',
                 *[f'component{i}' for i in range(1, 31)])


def _accessors(name):
    cap = name[:1].upper() + name[1:]
    return {name, f'get{cap}', f'set{cap}'} | ({f'set{name[2:]}'} if re.match(r'is[A-Z]', name) else set())


def _ctor_props(text, pos):
    """`val`/`var` names in a Kotlin primary constructor right after a class header ending at `pos`."""
    m = re.match(r'\s*(?:<[^>{]*>)?\s*(?:(?:@\w+(?:\([^)]*\))?|private|protected|internal|public)\s+)*'
                 r'(?:constructor\s*)?\(', text[pos:])
    if not m:
        return set()
    i, depth = pos + m.end(), 1
    start = i
    while i < len(text) and depth:
        depth += {'(': 1, ')': -1}.get(text[i], 0); i += 1
    return {p for n in re.findall(r'\b(?:val|var)\s+(\w+)', text[start:i]) for p in _accessors(n)}


def _scan(text, pkg, kotlin, facade):
    out = set()
    pattern = _KOTLIN if kotlin else _JAVA
    stack, depth, pending = [], 0, None   # stack: (fqn, depth at which its body opened)

    def add_class(fqn):
        out.update({(fqn, '<init>'), (fqn, '<clinit>')})
        if kotlin:
            out.update((fqn, g) for g in _KT_GENERATED)

    def owners():
        if stack:
            cur = stack[-1][0]
            outer = [s[0] for s in stack[:-1]]
            return [cur] + ([outer[-1]] if cur.endswith('$Companion') and outer else [])
        return [facade] if kotlin else []

    for m in pattern.finditer(text):
        if m['open']:
            depth += 1
            if pending:
                stack.append((pending, depth)); pending = None
        elif m['close']:
            if stack and stack[-1][1] == depth:
                stack.pop()
            depth = max(depth - 1, 0)
        elif m['cname'] or m['comp']:
            if m['dot']:
                continue  # `Foo.class` literal
            name = m['cname'] or 'Companion'
            if m['comp'] and m['cname'] is None:
                name = 'Companion'
            fqn = f'{stack[-1][0]}${name}' if stack else (f'{pkg}.{name}' if pkg else name)
            pending = fqn
            add_class(fqn)
            if kotlin:
                out.update((fqn, p) for p in _ctor_props(text, m.end()))
        elif kotlin and m['fname']:
            pending = None
            out.update((o, m['fname'].strip('`')) for o in owners())
        elif kotlin and m['pname']:
            out.update((o, a) for o in owners() for a in _accessors(m['pname']))
        elif not kotlin and m['jname']:
            if m['jtype'] in _NOT_TYPES or m['jname'] in _NOT_NAMES:
                continue
            pending = None
            out.update((o, m['jname']) for o in owners())
    if kotlin:
        out.add((facade, '<clinit>'))
    return out


def methods(src_root: Path) -> set[tuple[str, str]]:
    found = set()
    for path in sorted(Path(src_root).rglob('*')):
        if path.suffix not in ('.java', '.kt') or not path.is_file():
            continue
        raw = path.read_text(encoding='utf-8', errors='replace')
        text = _STRIP.sub(lambda m: '\n' * m[0].count('\n') + ('""' if m[0][:1] in '"\'' else ' '), raw)
        pm = _PKG.search(text)
        pkg = pm[1] if pm else ''
        kotlin = path.suffix == '.kt'
        facade = f'{pkg}.{path.stem}Kt' if pkg else f'{path.stem}Kt'
        found |= _scan(text, pkg, kotlin, facade)
    return found


def write(pairs, path: Path):
    Path(path).write_text(json.dumps(sorted(pairs), separators=(',', ':')), encoding='utf-8')


def read(path: Path) -> set[tuple[str, str]]:
    return {tuple(x) for x in json.loads(Path(path).read_text(encoding='utf-8'))}
