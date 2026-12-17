"""Morphe-style fingerprint baseline (concept from Morphe's public fingerprinting docs; no Morphe code).

Fingerprint of a v1 method: return type and parameter types (obfuscated types normalised to `L`), exact access
flags, and its string constants as a subset ("the candidate contains all of these strings"). A method with no
strings is fingerprinted by return, parameters and flags only. Matches iff exactly one v2 method satisfies it.
Fixed before calibration; never tuned.
"""
from ..migrate import normalize_descriptor


def match(old, new_methods, *, keep=frozenset()):
    want = normalize_descriptor(old['descriptor'], keep)
    hits = [m for m in new_methods
            if m['access'] == old['access'] and normalize_descriptor(m['descriptor'], keep) == want
            and old['strings'] <= m['strings']]
    return hits[0] if len(hits) == 1 else None
