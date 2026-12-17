"""Deterministic source mutations of the P7-A synthetic set, with an exact mutation log.

Works on Java source text in the layout `scripts/gen-synth.py` writes (one-line `static` declarations closed by
`    }`, qualified one-line calls, `int acc` first, one `for` loop). Each mutation targets one service method and
logs its original identity `v1` and its identity after the change `v2` (dotted class, name, smali descriptor).
Expected outcomes follow the design: a parameter added to the method changes its signature, so the right answer
is `rejected`; every other operator keeps the method findable, so the right answer is `correct`. A decoy must
never be returned for the original (the original's truth stays the original).
"""
from dataclasses import dataclass
from pathlib import Path
from typing import Literal
import random, re, shutil

from .mapping import java_to_desc, obf_member
from .truth import Label

PKG = 'com.dexora.synth'
OPERATORS = ('rename_method', 'rename_class', 'move_method', 'extract_helper', 'inline_call', 'reorder',
             'add_decoy', 'change_unrelated_string', 'retype_param_obfuscated', 'add_param')
_DECL = re.compile(r'^    static (\S+) (\w+)\((.*)\) \{$')
_STR = re.compile(r'"([^"\\]*)"')


@dataclass(frozen=True)
class Mutation:
    op: str
    v1: tuple[str, str, str]
    v2: tuple[str, str, str] | None
    expect: Literal['correct', 'rejected']


class _Tree:
    def __init__(self, root):
        self.root = root
        self.files = {p.stem: p.read_text(encoding='utf-8') for p in sorted(root.glob('*.java'))}

    def methods(self, cls):
        """[(ret, name, params, start, end)] by line index; end is the closing `    }` line."""
        lines, out, start = self.files[cls].split('\n'), [], None
        for i, ln in enumerate(lines):
            m = _DECL.match(ln)
            if m:
                start = (m[1], m[2], m[3], i)
            elif ln == '    }' and start:
                out.append((*start, i)); start = None
        return out

    def services(self):
        return [c for c in self.files if c.startswith('Svc')]

    def sub_all(self, pattern, repl):
        for c in self.files:
            self.files[c] = re.sub(pattern, repl, self.files[c])

    def write(self, dst):
        pkg = dst / PKG.replace('.', '/')
        if dst.exists():
            shutil.rmtree(dst)
        pkg.mkdir(parents=True)
        for c, text in sorted(self.files.items()):
            (pkg / f'{c}.java').write_text(text, encoding='utf-8', newline='\n')


def _qual(t):
    return {'String': 'java.lang.String'}.get(t, f'{PKG}.{t}' if t[0].isupper() else t)


def _desc(ret, params):
    return java_to_desc(_qual(ret), [_qual(p.split()[0]) for p in params.split(', ') if p])


def _call_spans(text, cls, name):
    """(start, open_paren, close_paren) of every `cls.name(` call; arguments never hold unbalanced parens."""
    for m in re.finditer(rf'\b{re.escape(cls)}\.{re.escape(name)}\(', text):
        depth, i = 1, m.end()
        while depth:
            depth += {'(': 1, ')': -1}.get(text[i], 0); i += 1
        yield m.start(), m.end() - 1, i - 1


class _Mutator:
    def __init__(self, tree, rng):
        self.t, self.rng, self.touched, self.n = tree, rng, set(), 0

    def _names(self):
        from collections import Counter
        return Counter(m[1] for c in self.t.files for m in self.t.methods(c))

    def pick(self, cond=lambda c, m: True, cls_ok=lambda c: True):
        names = self._names()
        pool = [(c, m) for c in self.t.services() if c not in self.touched and cls_ok(c)
                for m in self.t.methods(c) if names[m[1]] == 1 and cond(c, m)]
        if not pool:
            raise ValueError('no eligible target left for this mutation')
        c, m = self.rng.choice(pool)
        self.touched.add(c)
        return c, m

    def other_class(self):
        pool = [c for c in self.t.services() if c not in self.touched]
        if not pool:
            raise ValueError('no class left for this mutation')
        c = self.rng.choice(pool); self.touched.add(c)
        return c

    def fresh(self, base):
        self.n += 1
        return f'{base}V{self.rng.randint(100, 999)}{self.n}'

    def lines(self, c):
        return self.t.files[c].split('\n')

    def block(self, c, m):
        return self.lines(c)[m[3]:m[4] + 1]

    def ident(self, c, m, name=None, params=None):
        return (f'{PKG}.{c}', name or m[1], _desc(m[0], m[2] if params is None else params))

    # --- operators: each returns (v1, v2) ---
    def rename_method(self):
        c, m = self.pick()
        new = self.fresh(m[1])
        self.t.sub_all(rf'\b{c}\.{m[1]}\(', f'{c}.{new}(')
        self.t.files[c] = self.t.files[c].replace(f' {m[1]}({m[2]}) {{', f' {new}({m[2]}) {{', 1)
        return self.ident(c, m), self.ident(c, m, new)

    def rename_class(self):
        c, m = self.pick()
        new = self.fresh(c)
        text = self.t.files.pop(c)
        self.t.files[new] = text
        self.t.sub_all(rf'\b{c}\b', new)
        self.touched.add(new)
        return self.ident(c, m), (f'{PKG}.{new}', m[1], _desc(m[0], m[2]))

    def move_method(self):
        c, m = self.pick(cls_ok=lambda c: len(self.t.methods(c)) >= 2)
        d = self.other_class()
        ls = self.lines(c)
        blk = ls[m[3]:m[4] + 1]
        lo, hi = m[3], m[4] + 1
        if ls[hi] == '':
            hi += 1
        elif ls[lo - 1] == '':
            lo -= 1
        del ls[lo:hi]
        self.t.files[c] = '\n'.join(ls)
        dt = self.t.files[d].rstrip('\n')
        assert dt.endswith('}')
        self.t.files[d] = dt[:-1] + '\n' + '\n'.join(blk) + '\n}\n'
        self.t.sub_all(rf'\b{c}\.{m[1]}\(', f'{d}.{m[1]}(')
        return self.ident(c, m), self.ident(d, m)

    def extract_helper(self):
        c, m = self.pick()
        ls = self.lines(c)
        s = next(i for i in range(m[3], m[4]) if ls[i].startswith('        for ('))
        e = next(i for i in range(s, m[4]) if ls[i] == '        }')
        helper = self.fresh(m[1] + 'Step')
        loop = ls[s:e + 1]
        ls[s:e + 1] = [f'        acc = {c}.{helper}(acc, a);']
        end = m[4] - (e - s)
        ls[end + 1:end + 1] = ['', f'    static int {helper}(int acc, int a) {{', *loop, '        return acc;', '    }']
        self.t.files[c] = '\n'.join(ls)
        return self.ident(c, m), self.ident(c, m)

    def inline_call(self):
        c, m = self.pick(cond=lambda c, m: any(re.search(r'\bUt\d+\.mix\d\(acc\)', x) for x in self.block(c, m)))
        ls = self.lines(c)
        i = next(i for i in range(m[3], m[4]) if re.search(r'\bUt\d+\.mix\d\(acc\)', ls[i]))
        ut, fn = re.search(r'\b(Ut\d+)\.(mix\d)\(acc\)', ls[i]).groups()
        expr = re.search(rf'static int {fn}\(int a\) \{{\n        return (.+);', self.t.files[ut])[1]
        ls[i] = ls[i].replace(f'{ut}.{fn}(acc)', '(' + re.sub(r'\ba\b', 'acc', expr) + ')', 1)
        self.t.files[c] = '\n'.join(ls)
        return self.ident(c, m), self.ident(c, m)

    def reorder(self):
        c, m = self.pick(cls_ok=lambda c: len(self.t.methods(c)) >= 2)
        ls = self.lines(c)
        ms = self.t.methods(c)
        blocks = ['\n'.join(ls[x[3]:x[4] + 1]) for x in ms]
        head = '\n'.join(ls[:ms[0][3]])
        self.t.files[c] = head + '\n' + '\n\n'.join(reversed(blocks)) + '\n}\n'
        return self.ident(c, m), self.ident(c, m)

    def add_decoy(self):
        c, m = self.pick()
        d = self.other_class()
        twin = self.fresh(m[1] + 'Alt')
        blk = self.block(c, m)
        blk[0] = blk[0].replace(f' {m[1]}(', f' {twin}(', 1)
        dt = self.t.files[d].rstrip('\n')
        self.t.files[d] = dt[:-1] + '\n' + '\n'.join(blk) + '\n}\n'
        main = self.t.files['Main'].split('\n')
        sites = [x for x in main if f'{c}.{m[1]}(' in x]
        end = next(i for i, x in enumerate(main) if x.startswith('        System.out.println(total'))
        main[end:end] = ['        log("decoy phase");', *[x.replace(f'{c}.{m[1]}(', f'{d}.{twin}(') for x in sites]]
        self.t.files['Main'] = '\n'.join(main)
        return self.ident(c, m), self.ident(c, m)

    def change_unrelated_string(self):
        c, m = self.pick(cond=lambda c, m: len(set(_STR.findall('\n'.join(self.block(c, m))))) >= 2)
        ls = self.lines(c)
        i = next(i for i in range(m[3], m[4]) if _STR.search(ls[i]))
        old = _STR.search(ls[i])[1]
        ls[i] = ls[i].replace(f'"{old}', f'"{old.strip()} (updated)', 1)
        self.t.files[c] = '\n'.join(ls)
        return self.ident(c, m), self.ident(c, m)

    def retype_param_obfuscated(self):
        mdl = lambda p: [x.split()[0] for x in p.split(', ') if x.startswith('Mdl')]
        c, m = self.pick(cond=lambda c, m: len(mdl(m[2])) >= 1 and len(set(mdl(m[2]))) == len(mdl(m[2])))
        old = mdl(m[2])[0]
        new = self.rng.choice(sorted(x for x in self.t.files if x.startswith('Mdl') and x not in mdl(m[2])))
        params = m[2].replace(f'{old} ', f'{new} ', 1)
        self.t.files[c] = self.t.files[c].replace(f' {m[1]}({m[2]}) {{', f' {m[1]}({params}) {{', 1)
        for f in self.t.files:
            text = self.t.files[f]
            for s, o, e in sorted(_call_spans(text, c, m[1]), reverse=True):
                text = text[:o] + text[o:e].replace(f'new {old}(', f'new {new}(') + text[e:]
            self.t.files[f] = text
        return self.ident(c, m), self.ident(c, m, params=params)

    def add_param(self):
        c, m = self.pick()
        params = m[2] + ', int extra'
        text = self.t.files[c].replace(f' {m[1]}({m[2]}) {{', f' {m[1]}({params}) {{', 1)
        ls = text.split('\n')
        i = next(i for i in range(m[3], m[4]) if ls[i].startswith('        int acc = '))
        ls[i] = ls[i].replace('int acc = ', 'int acc = extra + ', 1)
        self.t.files[c] = '\n'.join(ls)
        for f in self.t.files:
            text, base = self.t.files[f], 'n' if f == 'Main' else 'acc'
            for s, o, e in sorted(_call_spans(text, c, m[1]), reverse=True):
                text = text[:e] + f', {base} + 5' + text[e:]
            self.t.files[f] = text
        return self.ident(c, m), self.ident(c, m, params=params)


def generate(src: Path, dst: Path, seed: int, ops: int, *, only=None) -> list[Mutation]:
    """Copy the source set `src` (the directory holding `com/`) to `dst`, apply `ops` mutations, log them.

    Operators cycle through `only` (default: all) in a seed-shuffled order, so `ops >= len(only)` covers each;
    every mutation targets a class no earlier mutation in this variant touched.
    """
    rng = random.Random(seed)
    tree = _Tree(Path(src) / PKG.replace('.', '/'))
    pool, seq = list(only or OPERATORS), []
    while len(seq) < ops:
        p = pool[:]; rng.shuffle(p); seq += p
    mut, log = _Mutator(tree, rng), []
    for op in seq[:ops]:
        v1, v2 = getattr(mut, op)()
        log.append(Mutation(op, v1, v2, 'rejected' if op == 'add_param' else 'correct'))
    tree.write(Path(dst))
    return log


def truth(mutations, m1, m2) -> dict:
    """Obfuscated v1 member -> Label, for every mutation whose v1 method is a real method of the v1 DEX.

    `correct` mutations are `matchable` to the v2 method's obfuscated member, or `no_truth` if R8 did not keep
    it as one method; `rejected` mutations are labelled `deleted` (the right outcome is a rejection)."""
    def find(mp, ident):
        xs = {obf_member(mp, x) for x in mp.methods if not x.inlined and not x.synthesized
              and (x.orig_class, x.orig_name, x.orig_desc) == tuple(ident)}
        return next(iter(xs)) if len(xs) == 1 else None
    out = {}
    for mu in mutations:
        k1 = find(m1, mu.v1)
        if k1 is None:
            continue
        if mu.expect == 'rejected':
            out[k1] = Label('deleted'); continue
        k2 = find(m2, mu.v2) if mu.v2 else None
        out[k1] = Label('matchable', k2) if k2 else Label('no_truth')
    return out
