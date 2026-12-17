"""Ground-truth labels for one version pair, from two R8 mappings and (optionally) the v2 source tree.

Identity of a method is its original class + name + descriptor. Labels per obfuscated v1 member:
- matchable: identity present exactly once in v2's DEX; v2_member is its obfuscated v2 member.
- changed:   same original class + name in v2 with another descriptor, or same name + descriptor in another class.
- deleted:   declared in v1's source, absent from v2's mapping (incl. inline frames) and from v2's source; the
             correct outcome is rejection. Library or generated code (not in v1's source) is never `deleted`.
- no_truth:  synthetic, duplicated identity, present in v2 source but not in v2's DEX, or no source to decide.
"""
from collections import Counter
import re
from dataclasses import dataclass
from typing import Literal

from .mapping import obf_member


@dataclass(frozen=True)
class Label:
    kind: Literal['matchable', 'deleted', 'changed', 'no_truth']
    v2_member: str | None = None


_NUMBERED_NAME = re.compile(r'\$lambda[$-]\d+$')   # Kotlin lambda bodies: `f$lambda$0`, older `f$lambda-0`
_NUMBERED_CLASS = re.compile(r'\$\d+(\$|$)')       # anonymous/local classes: `A$1`, `A$load$2`, `A$load$2$1`


def is_synthetic(orig_class, orig_name):
    """Compiler-generated or compiler-numbered identities. Numbered ones are renumbered between releases, so a
    name match (or its absence) says nothing about which method survived: their labels would be guesses."""
    simple = orig_class.rsplit('.', 1)[-1]
    # `$` in a method name is compiler-made in practice: lambdas, accessors, `$default`, serializer `write$Self`,
    # and Kotlin `internal` mangling (`f$module_release`, whose module name may carry the version code).
    if '$' in orig_name or _NUMBERED_NAME.search(orig_name) or _NUMBERED_CLASS.search(simple):
        return True
    return (orig_name.startswith(('lambda$', 'access$', '$')) or orig_name.endswith('$default')
            or '$$' in orig_class or '-$$' in orig_class or simple.endswith('$WhenMappings')
            or '$$' in orig_name or 'ExternalSynthetic' in orig_class)


def _real(mp):
    return [x for x in mp.methods if not x.inlined]


def label_pair(m1, m2, src2_methods, src1_methods=None):
    ident = lambda x: (x.orig_class, x.orig_name, x.orig_desc)
    r1, r2 = _real(m1), _real(m2)
    members1 = {}
    for x in r1:
        members1.setdefault(ident(x), set()).add(obf_member(m1, x))
    members2 = {}
    for x in r2:
        members2.setdefault(ident(x), set()).add(obf_member(m2, x))
    cls_name2 = {(x.orig_class, x.orig_name) for x in r2}
    name_desc2 = Counter((x.orig_name, x.orig_desc) for x in r2)
    any2 = {(x.orig_class, x.orig_name) for x in m2.methods}  # includes inline frames
    names1 = {(x.orig_class, x.orig_name) for x in m1.methods}
    # Same-class, same-descriptor methods new in v2: a vanished v1 method may have been renamed to one of them.
    newcomers2 = {(x.orig_class, x.orig_desc) for x in r2 if (x.orig_class, x.orig_name) not in names1}
    classes2 = {x.orig_class for x in m2.methods}
    simple = lambda c: re.split(r'[.$]', c)[-1]
    # A v1 class gone from v2 whose simple name reappears elsewhere moved; its own types moved with it, so the
    # method's descriptor changes too and the exact `changed` test misses it.
    moved2 = {(simple(x.orig_class), x.orig_name) for x in m2.methods}
    out = {}
    for x in r1:
        key = obf_member(m1, x)
        i = ident(x)
        if x.synthesized or is_synthetic(x.orig_class, x.orig_name) or len(members1[i]) > 1:
            out[key] = Label('no_truth'); continue
        if i in members2:
            v2 = members2[i]
            out[key] = Label('matchable', next(iter(v2))) if len(v2) == 1 else Label('no_truth')
            continue
        if (x.orig_class, x.orig_name) in cls_name2 or name_desc2[(x.orig_name, x.orig_desc)]:
            out[key] = Label('changed'); continue
        if src2_methods is None or (x.orig_class, x.orig_name) in any2 or (x.orig_class, x.orig_name) in src2_methods:
            out[key] = Label('no_truth'); continue
        if src1_methods is not None and (x.orig_class, x.orig_name) not in src1_methods:
            out[key] = Label('no_truth'); continue  # not visible in v1 source (library, generated): no evidence
        if x.orig_class not in classes2 and (simple(x.orig_class), x.orig_name) in moved2:
            out[key] = Label('no_truth'); continue  # the class moved: where the method went is not in the names
        if (x.orig_class, x.orig_desc) in newcomers2:
            out[key] = Label('no_truth'); continue  # renamed or replaced: names cannot tell
        out[key] = Label('deleted')
    return out
