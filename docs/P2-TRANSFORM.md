# P2: Structured transformations with semantic matching

Status: implemented on the project-owned fixture only. Not a security boundary for hostile APKs.

## Purpose

P0 hard-coded the fixture patch (`dexora/core.py`). P2 expresses the same change as a
declarative JSON spec whose method targets are found by *meaning* (return type, opcode
shape, string usage, call relations) via the P1 index, not by class/method name. This is
the foundation for P3 (generated plans) and P5 (cross-version migration).

## Spec format (`spec_version` 1)

```json
{
  "spec_version": 1,
  "package": "com.dexora.fixture",
  "description": "...",
  "operations": [
    {"op": "set_string_resource", "name": "app_name", "expect": "Dexora Fixture", "value": "Dexora Verified"},
    {"op": "set_boolean_return",
     "target": {"returns": "Z", "shape": "const/4 0x0|return", "called_by": {"uses_string": "MODE: LARGE"}},
     "expect": false, "value": true},
    {"op": "replace_string_literal", "target": {"uses_string": "UNCHANGED: READY"},
     "expect": "UNCHANGED: READY", "value": "UNCHANGED: OK", "count": 1}
  ]
}
```

- Operations: `set_string_resource`, `set_boolean_return`, `replace_string_literal`.
- Selector keys: `class`, `name`, `descriptor`, `returns`, `shape`, `uses_string`,
  `calls` (member reference), `called_by` (nested selector, max depth 3).
- Text values are restricted to `[A-Za-z0-9 .,:;!?()\-_+/]{1,80}`; resource names to
  `[a-z][a-z0-9_]{0,63}`. Unknown keys, unknown ops, other packages, no-ops and duplicate
  targets are rejected.

## Guarantees (fail closed)

1. **Exactly-one resolution.** Every selector must match exactly one indexed method.
2. **Preconditions before writes.** `apply` resolves every operation and checks every
   precondition (`expect`) before writing any file.
3. **Diff invariant.** After apply, the tree is re-indexed and `check_diff` requires that only
   targeted files, resources, methods (and their instructions/refs), `app` (only for
   `app_name`) and `meta.source_digest` changed, and that every targeted file changed.
4. **Postconditions.** `verify` re-resolves each target on the rebuilt and re-decoded tree and
   checks the new values.
5. **Manifest unchanged.** Package, permissions and components must not change.

## Pipeline integration

`dexora/pipeline.py` applies `specs/p0-fixture.json` for the patched stage (roundtrip uses the
no-op path). The independent P0 `core.verify` check is retained. The report gains
`transform.{spec,resolved,changed_tables,postconditions}`; `scripts/compare-evidence.py`
requires postconditions PASS and identical resolution across clean repeats.

## Verification

- `tests/test_transform.py`: semantic resolution, byte-identical output to the P0 hard-coded
  patch, literal replacement, fail-closed preconditions (no writes), spec validation, diff
  invariant (collateral change and unchanged target), CLI.
- Real decoded fixture tree (`tests/data/fixture-decoded/`, text files from CI static artifact
  of run 50026488483, decoded with pinned Apktool 2.12.1) exercises both index and transform.
- Full Android integration CI (build, sign, emulator UI check) for the spec-driven patch.

## Limits

- Only three operation kinds; no structural code edits (insert/delete instructions).
- Shape matching is exact on a normalized opcode/literal sequence; P5 evaluates robustness
  across fixture versions.
