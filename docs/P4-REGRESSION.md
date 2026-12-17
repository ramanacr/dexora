# P4: Broad regression verification

Status: implemented for the project-owned fixture only.

## What runs

`python -m dexora.pipeline ... --matrix specs/regression` (both CI static repeats and both
emulator repeats) adds one stage per regression spec, named `v-<spec>`:

1. Decode the signed original with pinned Apktool 2.12.1; index it (P1).
2. Apply the spec (P2); index the applied tree ("applied digest").
3. Rebuild, align, sign with the disposable key, re-decode.
4. Require: decoded smali and canonical resource XML identical to the applied tree; **re-decoded
   index equal to the applied tree's index** except the raw-byte hash of XML files the spec
   rewrote (Apktool re-encodes them; `pipeline.rebuild_equivalent`); spec postconditions;
   index-diff invariant against the original; manifest unchanged.
5. On the dedicated API 35 emulator: install, launch, UI dump, and check label, mode text,
   marker text and actual text size against expectations **derived from the spec**
   (`pipeline.ui_expect`).

`scripts/compare-evidence.py` requires at least four matrix entries, identical across the two
clean repeats in semantic fingerprint, index digest, resolution, changed tables and UI
expectations, plus runtime `ui_smoke` PASS in the runtime comparison.

## Matrix (`specs/regression/`)

| Spec | Operations | Expected UI |
|---|---|---|
| `rebrand` | app_name → "Dexora Rebrand" | label changed; 14 sp; marker unchanged |
| `large-text` | semantic boolean flag false → true | label unchanged; 24 sp |
| `marker-literal` | "UNCHANGED: READY" → "UNCHANGED: STEADY" | only the marker changes |
| `combined` | all three kinds, two edits in one smali file | label, 24 sp, marker all changed |

## Negative cases (`specs/rejected/`, unit tests on synthetic and real decoded trees)

Wrong precondition, ambiguous selector, no match, boolean precondition not holding,
foreign package, unsafe text. Each must raise `Rejected` with no file written.

## Unit coverage (`tests/test_regression.py`)

Every operation kind is covered; each regression spec changes exactly the resolved files and the
expected values on both trees; rejected specs fail closed without writes; UI expectations and
`verify_ui` reject wrong label/size/marker/mode and non-1.0 font scale. The existing P0 runtime
evidence tests are unchanged (a boolean expectation maps to the original/P0 UI).
