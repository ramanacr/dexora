# P5: Cross-version migration benchmark

Status: implemented for the project-owned fixture (v1 and v2) only.

## Fixture v2 (`fixture-v2/`)

Same package, `versionCode` 2. Relative to v1:

- the large-text flag `useLargeText()` is renamed `largeModeEnabled()` and is called from a new
  helper `modeView()` instead of `onCreate`;
- a **decoy** flag `betaBannerEnabled()` with the identical opcode shape (`return false`) is added
  and drives a visible "BETA: OFF" line.

`fixture-v2/MIGRATION-TRUTH.json` maps each v1 target method to its v2 counterpart.

## Strategies (`dexora/migrate.py`)

| Strategy | How a v1 target is found on v2 |
|---|---|
| `pinned` | v1 class + descriptor (what a name-based patch does) |
| `selector` | the spec's own selector, unchanged |
| `fingerprint` | candidates must match return type, parameter list and the operation's precondition; ranked by `0.25·shape + 0.25·Jaccard(own strings) + 0.5·Jaccard(call-site context)`, where call-site context is the strings used within 6 instructions after each call (how the result is consumed). The best must be unique, ≥ 0.5, and lead by ≥ 0.25; otherwise reject. |

Outcomes per target: `correct`, `wrong` (resolved, but not the ground-truth method) or `rejected`
(fail closed). The gate is **zero `wrong` for every strategy** and **full fingerprint coverage**.

`migrate_spec` keeps a selector that already resolves to the fingerprint match on v2, and otherwise
pins the target to the matched v2 method. The migrated spec then goes through the full P2 checks.

## Benchmark specs

`specs/p0-fixture.json`, all of `specs/regression/`, plus `specs/benchmark/` with deliberately
weak v1 selectors: `weak-shape` (unique on v1, ambiguous on v2 because of the decoy) and
`by-name` (the method is renamed).

Synthetic trees (unit tests), 7 targets:

| Strategy | correct | wrong | rejected |
|---|---|---|---|
| pinned | 2 | 0 | 5 |
| selector | 5 | 0 | 2 |
| fingerprint | 7 | 0 | 0 |

Real Apktool-decoded trees in CI (P0 Android integration run 50029906727, both repeats identical)
give the same table: fingerprint 7/0/0, selector 5/0/2, pinned 2/0/5; all seven migrated specs
applied; the migrated P0 spec on v2 kept its semantic selector, rebuilt to 24 px on the emulator,
and "BETA: OFF" stayed visible. The real decoded v2 tree is in `tests/data/fixture-v2-decoded/`.

The decoy scores 0.5 against the flag's 1.0 (margin 0.5). If the decoy is given the flag's
call-site context, fingerprinting rejects rather than guessing (unit-tested).

## CI (`--benchmark specs/benchmark`)

Both static and emulator repeats build and sign v2, decode v1 and v2 with pinned Apktool,
run the benchmark on the real decoded trees (gate as above), apply the migrated P0 spec to v2,
rebuild, sign and re-decode it (re-decoded index must equal the applied index apart from re-encoded rewritten XML;
postconditions; diff invariant), and on the API 35 emulator check label, 24 sp mode text,
unchanged marker **and the untouched decoy line "BETA: OFF"**. `compare-evidence.py` requires the
benchmark and the v2 result to be identical across clean repeats. The decoded v2 text tree is
uploaded with the static evidence for real-tree unit tests.

## Limits

One class, two versions, hand-designed changes; the weights and thresholds are tuned to this
fixture and are not evidence of performance on other apps. Fingerprints use only indexed
features (no data-flow analysis).
