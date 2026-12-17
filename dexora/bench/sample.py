"""Seeded stratified case sampling for one version pair (P7-B)."""
import random

from ..migrate import normalize_descriptor

SAMPLED_KINDS = ('matchable', 'changed')  # `no_truth` is never scored, so it is never sampled


def stratum(f, keep=frozenset()):
    """(has strings, obfuscated name, small body, obfuscated parameter types) of a v1 feature dict."""
    desc = f['descriptor'][f['descriptor'].index('('):]
    params = desc[:desc.index(')') + 1]
    return (bool(f['strings']), len(f['name']) <= 2, (f['instruction_count'] or 0) <= 10,
            normalize_descriptor(params, keep) != params)


def stratified(labels, features_v1, *, seed, cap=500, deleted_cap=100, keep=frozenset()):
    """Up to `cap` matchable/changed v1 members, round-robin over strata, plus up to `deleted_cap` deleted ones."""
    rng = random.Random(seed)
    strata = {}
    for mem in sorted(labels):
        if labels[mem].kind in SAMPLED_KINDS and mem in features_v1:
            strata.setdefault(stratum(features_v1[mem], keep), []).append(mem)
    for key in sorted(strata):
        rng.shuffle(strata[key])
    picked, queues = [], [strata[k] for k in sorted(strata)]
    while len(picked) < cap and any(queues):
        for q in queues:
            if q and len(picked) < cap:
                picked.append(q.pop())
    deleted = sorted(m for m in labels if labels[m].kind == 'deleted' and m in features_v1)
    rng.shuffle(deleted)
    return picked + deleted[:deleted_cap]
