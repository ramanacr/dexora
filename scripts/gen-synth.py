#!/usr/bin/env python3
"""Generate the P7-A synthetic Java source set `fixture-synth/src` (run once; the output is committed).

Plain Java (java.* only), deterministic from a fixed seed. The layout is a contract with
`dexora/bench/mutate.py`:
- one top-level class per file in package com.dexora.synth;
- service classes `SvcNN` hold `static` methods declared on one line as `    static RET NAME(PARAMS) {` and
  closed by a line `    }`; every method name is unique across the set except deliberate overloads;
- every call to a service or util method is qualified (`SvcNN.name(...)`) and sits on one line;
- every service method takes `int a`, declares `int acc` first, and has one `for` loop;
- util leaf calls are written `UtNN.mixK(acc)`;
- model classes `MdlNN` share one shape (`v`, `s`, `weight()`) and escape into `Main.SINK`, so R8 keeps them.
Bodies are large and every method has several call sites, so R8 keeps most of them as separate methods.
"""
from pathlib import Path
import argparse, random

PKG = 'com.dexora.synth'
N_SVC, N_MDL, N_UT, UT_METHODS = 48, 12, 6, 3
VERBS = ['load', 'save', 'sync', 'fetch', 'parse', 'merge', 'scan', 'build', 'check', 'apply', 'render', 'queue',
         'flush', 'index', 'resolve', 'encode', 'decode', 'update', 'prune', 'track']
NOUNS = ['Order', 'Item', 'User', 'Cart', 'Token', 'Feed', 'Page', 'Track', 'Album', 'Note', 'Task', 'Event',
         'Session', 'Cache', 'Report', 'Route', 'Quote', 'Badge', 'Draft', 'Entry']
PAST = ['loaded', 'saved', 'synced', 'missing', 'stale', 'merged', 'skipped', 'rejected', 'queued', 'flushed',
        'expired', 'ready']
SIGS = [('int a',), ('int a', 'String t'), ('Mdl m', 'int a'), ('long b', 'int a'), ('String t', 'Mdl m', 'int a'),
        ('Mdl m', 'Mdl k', 'int a')]
RETS = ['int', 'int', 'String', 'boolean', 'long']
PRIMES = [31, 37, 41, 43, 47, 53, 59, 61]


def head(name, public=False):
    return f'package {PKG};\n\n{"public " if public else ""}final class {name} {{\n'


def conv(ret, call):
    return {'int': call, 'long': f'(int) {call}', 'boolean': f'{call} ? 1 : 0', 'String': f'{call}.length()'}[ret]


def arg(p, base, r):
    t = p.split()[0]
    if t == 'int':
        return f'{base} + {r}'
    if t == 'long':
        return f'(long) {base} * {r + 2}'
    if t == 'String':
        return f'String.valueOf({base} + {r})'
    return f'new {t}({base} + {r}, String.valueOf({base}))'


def call_line(lhs, m, base, rng):
    args = ', '.join(arg(p, base, rng.randint(1, 97)) for p in m['params'])
    call = f"{m['c']}.{m['n']}({args})"
    return f"        {lhs} += {conv(m['ret'], call)};"


def consts(rng, ut_names):
    mask = rng.choice([15, 31, 63])
    return {'p': rng.choice(PRIMES), 's': rng.randint(2, 9), 'mask': mask, 'val': rng.randint(0, mask),
            'cnt': rng.randint(4, 12), 'sent': rng.randint(1000, 99999), 'ut': rng.choice(ut_names)}


def body(m, callees, rng):
    """Lines of a service method body, from the method's constants `k` (a look-alike shares them)."""
    k = m['k']
    seed = ['a']
    for p in m['params']:
        t, n = p.split()
        if t == 'String':
            seed.append(f'{n}.length()')
        elif t == 'long':
            seed.append(f'(int) ({n} ^ ({n} >>> 7))')
        elif t.startswith('Mdl'):
            seed.append(f'{n}.weight()')
    s = m['strs']
    out = [f'        int acc = {" + ".join(seed)};',
           f'        for (int i = 0; i < {k["cnt"]} + (a & 7); i++) {{',
           f'            acc = acc * {k["p"]} + (i ^ (acc >>> {k["s"]}));',
           f'            if ((acc & {k["mask"]}) == {k["val"]}) {{',
           f'                Main.log("{s[0]} " + acc);' if s else '                acc ^= i;',
           '            }',
           '        }',
           f'        acc += {k["ut"]}(acc);']
    for c in callees:
        out.append(call_line('acc', c, 'acc', rng))
    for p in m['params']:
        t, n = p.split()
        if t.startswith('Mdl'):
            out.append(f'        acc += {n}.v;')
    for x, extra in enumerate(s[1:]):
        out += [f'        if (acc == {k["sent"] + 7 * x}) {{', f'            Main.log("{extra}");', '        }']
    ret = {'int': 'acc', 'long': f'(long) acc * {k["p"]}L', 'boolean': '(acc & 1) == 0',
           'String': f'"{s[-1]}" + acc' if s else 'Integer.toHexString(acc)'}[m['ret']]
    out.append(f'        return {ret};')
    return out


def generate(seed=7):
    rng = random.Random(seed)
    files = {}
    mdls = [f'Mdl{i:02d}' for i in range(N_MDL)]
    for name in mdls:
        files[name] = head(name) + (
            '    final int v;\n    final String s;\n\n'
            f'    {name}(int v, String s) {{\n        this.v = v;\n        this.s = s;\n        Main.SINK.add(this);\n    }}\n\n'
            '    int weight() {\n        int w = v;\n'
            f'        for (int i = 0; i < {rng.randint(3, 9)} + (v & 3); i++) {{\n'
            f'            w = w * {rng.choice(PRIMES)} + s.length() + i;\n        }}\n        return w;\n    }}\n}}\n')
    ut_names = []
    for i in range(N_UT):
        name = f'Ut{i:02d}'
        meths = []
        for j in range(UT_METHODS):
            meths.append(f'    static int mix{j}(int a) {{\n        return a * {rng.choice(PRIMES)} + {rng.randint(1, 99)};\n    }}\n')
            ut_names.append(f'{name}.mix{j}')
        files[name] = head(name) + '\n'.join(meths) + '}\n'
    phrases = [f'{n.lower()} {p}' for n in NOUNS for p in PAST]
    rng.shuffle(phrases)
    phrases = phrases[:70]
    # Declare service methods first, so call chains can point forward (Svc i calls Svc j > i: no recursion).
    svcs = []
    for i in range(N_SVC):
        cls = f'Svc{i:02d}'
        pairs = rng.sample([(v, n) for v in VERBS for n in NOUNS], rng.randint(3, 4))
        ms = []
        for v, n in pairs:
            params = [p.replace('Mdl', rng.choice(mdls), 1) if p.startswith('Mdl') else p
                      for p in rng.choice(SIGS)]
            if len(params) == 3 and params[0].startswith('Mdl') and params[0].split()[0] == params[1].split()[0]:
                params[1] = f'{rng.choice([x for x in mdls if x != params[0].split()[0]])} k'
            strs = rng.sample(phrases, rng.choice([0, 1, 1, 2, 2, 3]))
            ms.append({'c': cls, 'n': f'{v}{n}{i:02d}', 'ret': rng.choice(RETS), 'params': params, 'strs': strs,
                       'k': consts(rng, ut_names)})
        svcs.append(ms)
    for i in rng.sample(range(N_SVC), 8):  # overloads: same name, another parameter list
        base = svcs[i][0]
        other = next(s for s in SIGS if len(s) != len(base['params']))
        params = [p.replace('Mdl', rng.choice(mdls), 1) if p.startswith('Mdl') else p for p in other]
        svcs[i].append({**base, 'params': params, 'ret': 'int', 'strs': rng.sample(phrases, 1), 'overload': True,
                        'k': consts(rng, ut_names)})
    for i in rng.sample(range(N_SVC - 1), 6):  # look-alike pairs: same signature and strings, other class
        src = svcs[i][0]
        j = rng.choice([x for x in range(N_SVC) if x != i])
        v, n = rng.choice(VERBS), rng.choice(NOUNS)
        twin = {**src, 'c': f'Svc{j:02d}', 'n': f'{v}{n}Like{j:02d}'}
        svcs[j].append(twin)
    all_ms = [m for ms in svcs for m in ms]
    for i, ms in enumerate(svcs):
        cls = f'Svc{i:02d}'
        blocks = []
        for m in ms:
            later = [x for x in all_ms if i < int(x['c'][3:]) <= i + 8]
            callees = rng.sample(later, min(len(later), rng.randint(0, 2)))
            lines = body(m, callees, rng)
            blocks.append(f'    static {m["ret"]} {m["n"]}({", ".join(m["params"])}) {{\n' + '\n'.join(lines) + '\n    }\n')
        files[cls] = head(cls) + '\n'.join(blocks) + '}\n'
    calls = []
    for phase in range(2):
        order = all_ms[:]
        rng.shuffle(order)
        calls.append(f'        log("phase {phase}");')
        for idx, m in enumerate(order):
            calls.append(call_line('total', m, 'n', rng))
            if idx % 4 == 3:
                calls.append(f'        log("{rng.choice(phrases)}");')
    files['Main'] = (f'package {PKG};\n\nimport java.util.ArrayList;\n\npublic final class Main {{\n'
                     '    static final ArrayList<Object> SINK = new ArrayList<>();\n\n'
                     '    static void log(String s) {\n        System.out.println(s);\n    }\n\n'
                     '    public static void main(String[] args) {\n        int n = args.length;\n        int total = 0;\n'
                     + '\n'.join(calls) + '\n        System.out.println(total + " " + SINK.size());\n    }\n}\n')
    return files


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('--out', type=Path, default=Path(__file__).resolve().parents[1] / 'fixture-synth' / 'src')
    ap.add_argument('--seed', type=int, default=7)
    a = ap.parse_args()
    pkg = a.out / PKG.replace('.', '/')
    pkg.mkdir(parents=True, exist_ok=True)
    for old in pkg.glob('*.java'):
        old.unlink()
    for name, text in sorted(generate(a.seed).items()):
        (pkg / f'{name}.java').write_text(text, encoding='utf-8', newline='\n')
    print(f'{len(list(pkg.glob("*.java")))} classes -> {pkg}')


if __name__ == '__main__':
    main()
