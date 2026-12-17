# P3: Plan generation with explicit approval

Status: implemented for the project-owned fixture only. Not a security boundary for hostile APKs.

## Flow

```
goal (text) ──► planner ──► P2 spec ──► validate + dry-run on a copy ──► plan.json (PENDING_APPROVAL)
                                                                       │
                              human reviews plan.json ──► approval.json (bound to plan_sha256)
                                                                       │
plan.json + approval.json + decoded tree ──► hash, approval, index-drift checks ──► transform.run
```

`python -m dexora.plan create <decoded> "<goal>" -o plan.json [--provider offline|claude]`
`python -m dexora.plan approve plan.json --approver "<name>" -o approval.json`
`python -m dexora.plan apply plan.json approval.json <decoded> --out <new dir>`

## Plan record

`plan_version`, `goal`, `provider`, `model`, `index_digest` (P1 canonical digest of the tree
planned against), `rationale`, `spec`, `resolved` targets, `changed_tables` from the dry run,
`status`, and `plan_sha256` (SHA-256 of the canonical JSON of all other fields).

## Controls

- **Planner output is untrusted.** Every spec passes `transform.validate` (package locked to the
  fixture, three operation kinds, safe-text allowlist, no unknown keys) and a full dry run on a
  disposable copy (exactly-one resolution, preconditions, index-diff invariant, postconditions).
  An empty or unresolvable spec is rejected.
- **Approval is explicit and hash-bound.** `approve` produces a separate record naming the exact
  `plan_sha256`; any edit to the plan breaks the hash, and a re-hashed edited plan no longer
  matches the approval.
- **No drift.** `apply_plan` re-indexes the target tree and requires the planned `index_digest`,
  and requires the same resolution as the approved plan.
- **Non-destructive.** Apply works on a copy in a new output directory; the input is never modified.

## Providers

- `offline` (default, used in CI): deterministic rules for "rename the app to \"…\"",
  "enable large text" (found semantically: a `Z`-returning `const/4 0x0|return` method whose
  caller uses a string containing `LARGE`) and "replace \"A\" with \"B\"". Unknown goals are rejected.
- `claude` (optional, opt-in): official `anthropic` Python SDK, imported lazily (not a project
  dependency); model `claude-opus-5-5`, adaptive thinking, effort `high`, structured JSON output
  (`output_config.format`), server-side refusal fallbacks (`server-side-fallback-2026-07-01`,
  `fallbacks="default"`). A refusal or early stop is rejected. The prompt contains only the
  compact index context of the fixture and the goal. Credentials: `ant auth login` or
  `ANTHROPIC_API_KEY`; none are stored by Dexora. Tests use a fake client; CI makes no API calls.

## Verification

`tests/test_plan.py`: offline plan reproduces `specs/p0-fixture.json` on the synthetic and real
decoded trees; determinism and input immutability; approval required/bound/decision checked;
tampered and re-hashed plans refused; index drift refused; Claude request shape and
untrusted-output rejection (refusal, truncation, invalid JSON, wrong package, ambiguous selector,
empty plan); CLI create/approve/apply.
