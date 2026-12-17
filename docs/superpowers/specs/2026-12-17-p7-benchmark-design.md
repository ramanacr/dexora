# P7 — Real-world matcher benchmark: design

Status: **approved by the owner, 17 December 2026** ("build all of P7 with hard gates"). Builder-check answers folded in. The go/no-go thresholds below are hard gates. The owner agreed that the P0-D gates do not block P7-B, because Apktool/AAPT never process third-party code. Date: 17 December 2026.

## Intent

ChatGPT's point 9 asked for an AI-assisted successor to Morphe that keeps patches working when apps update. Dexora P0–P6 proved the pipeline on one project-owned fixture with two versions. That shows the plumbing works, not that the core claim holds: that Dexora can find "the same method" in a newer, re-obfuscated release reliably enough to carry a patch, and that it rejects a case rather than guessing.

P7 measures that claim on real code, against a baseline, with exact ground truth. It answers the go/no-go questions from the original plan that were never measured: correct cross-version target identification, wrong-match rate, and AI token cost.

## Goals

1. A matcher benchmark over 5 or more real open-source Android apps, 3 or more release tags each, built with R8 obfuscation, with ground truth derived mechanically from R8 `mapping.txt`.
2. Report correct / wrong / rejected / coverage for the Dexora fingerprint matcher and for a Morphe-style baseline, per app and per version pair, reproducibly in CI.
3. Harden the matcher so it works under real obfuscation, first on a synthetic mutation suite built from our own fixture (P7-A), then on the real corpus (P7-B).
4. Optionally (P7-C, separately gated) measure the live Claude planner's token cost on a small batch.

## Non-goals

- No patching, signing, installing or emulator runs of third-party apps. P7 analyses code only.
- No publication of any APK, DEX, decoded tree or index database of a third-party app.
- No new product surface (UI, .NET port, catalogue).
- Not a general decompiler or security analysis tool.

## Anti-goals (failure even if the numbers look good)

- Tuning thresholds against the evaluation set until the numbers pass. Calibration and evaluation must use different version pairs.
- Ground truth that depends on someone's judgement. If the truth for a case is ambiguous, the case is excluded and counted, not guessed.
- Dropping hard cases (obfuscated parameter types, R8-merged classes) to make the numbers look better.

## Scope change (owner decision, 17 December 2026)

The rule "only the project-owned fixture is in scope; no arbitrary third-party APKs" is widened for P7 only, to:

> Open-source apps whose licence permits it, built by Dexora from their public source in CI, for analysis only. No APKs, DEX, decoded trees or index databases of those apps are committed, uploaded as artifacts, or published. Only reports are published: aggregate metrics, plus per-case method identifiers and match outcomes.

Everything else stays binding: no redistribution, production signing, personal devices, permission changes or integrity bypasses; MIT for Dexora's own code; the P0-D gates before any redistribution, production use or untrusted input. Built outputs live only in the runner workspace and the GitHub Actions cache, which only workflows can read.

## Approaches considered

| Approach | Trade-off | Decision |
|---|---|---|
| 1. Build open-source apps from source with R8; ground truth from `mapping.txt` | Exact, mechanical ground truth; heavier CI; some apps won't build | **Chosen (P7-B)** |
| 2. Use the APKs F-Droid publishes | Cheap, but often not obfuscated; ground truth by hand from source diffs; plainly "third-party APKs" | Rejected |
| 3. Generate many versions of our own fixture with scripted refactors + R8 | No scope change, fast, but synthetic: measures drift we invented | **Chosen as first step (P7-A)** |

## Design

### P7-A — Synthetic mutation suite (no third-party code)

- A new synthetic source set `fixture-synth/` (about 60–100 plain Java classes with real call graphs, strings, overloads and look-alikes; no Activity dependency), built with javac + R8 (the SDK's `r8.jar`) and emitting `mapping.txt`. The existing `fixture/` and `fixture-v2/` builds, selectors and emulator assertions stay exactly as they are; the P5 benchmark result (7/0/0) must stay unchanged.
- A mutation generator (`scripts/mutate-fixture.py`) produces N deterministic variants from a seed. Each mutation is one of: rename method/class, move method to another class, extract a helper, inline a call, reorder methods, add a look-alike decoy (same signature and strings, different call context), change an unrelated string, and add or remove parameters of obfuscated types.
- Each variant is built with R8. Ground truth comes from the mutation log plus `mapping.txt`, so it is exact. Expected outcomes per mutation: rename, move with the same descriptor, extract helper, reorder, unrelated string change, and parameter types switching between obfuscated classes (same descriptor after normalisation) → `correct`. Added or removed parameters, and decoys → the original must be found or the case `rejected`, never matched to the decoy; signature changes are expected `rejected`, consistent with the real-corpus identity rule below.
- Output: a few dozen version pairs that run in minutes in CI, and a regression suite for the matcher.

### P7-B — Real corpus

**Selection rules** (checked by a script and recorded in `bench/corpus.json`):
- On F-Droid. Licence GPL-2.0+/GPL-3.0/Apache-2.0/MIT/BSD (recorded per app). Gradle build with release `minifyEnabled true` (verified from the tagged `build.gradle(.kts)`, not assumed).
- Builds on a GitHub-hosted Ubuntu runner with the repo's own Gradle wrapper, in under 20 minutes per tag, with no proprietary SDKs, no private Maven repositories, and no signing secrets. Builds use `assembleRelease` with signing disabled or a throwaway debug key, and only the DEX and `mapping.txt` are kept.
- 3 or more consecutive release tags with at least a few months of changes between them.
- Mostly Java/Kotlin, not Flutter/React Native/native-heavy.
- Candidate pool, to be verified by the script, not assumed: AntennaPod, Fossify apps (Gallery, Calendar, File Manager), Catima, Aegis, Etar, NewPipe. Final picks: the first 5 that pass every rule.
- Each app pins commit SHA, Gradle wrapper checksum and JDK version in `bench/corpus.json`. A build failure on a tag is recorded and the tag is replaced by the next one; failures are not hidden.

**Ground truth from `mapping.txt`:**
- Identity of a method = original class + original name + original descriptor, all de-obfuscated. A v_N method and a v_N+1 method are "the same" when their original identities are equal.
- Excluded and counted as `no_truth`: synthetic and lambda methods (`lambda$…`, `$$ExternalSynthetic…`, `access$…`); methods whose original identity appears more than once in a version (R8 class merging or outlining); methods inlined or removed by R8 (not in the DEX).
- `changed`: the original class + name still exists in v_N+1 but with a different descriptor or in a different class (signature change, move or overload change). Reported separately and excluded from all gates, because strict identity cannot say whether a match is right.
- `deleted`: the original class + name is absent from v_N+1's `mapping.txt` (including inline frames) **and** from v_N+1's tagged source tree (checked by parsing the `.java`/`.kt` files for that method name in that class). The correct outcome is `rejected`. A method still in the source but inlined or stripped from the v_N+1 build is `no_truth`, not `deleted`.

**Case sampling:** for each version pair, a seeded stratified sample of up to 500 v_N methods. Strata cover: has string constants / has none; obfuscated / kept name; small / large body; with / without obfuscated parameter types; plus all `deleted` methods up to 100. The seed and sample are stored in the report.

**Split:** for each app, the first version pair is the calibration set (thresholds and weights may be tuned on it) and later pairs are the evaluation set (never tuned on). The report keeps them separate.

### Matcher changes (Dexora fingerprint)

Grounded in what the current `dexora/migrate.py` does:
- **Type normalisation.** Obfuscated types in descriptors are mapped to a placeholder `L` (the same idea Morphe uses), using a deterministic test: a short segment under a short package, or absence from the app's `-keep` set when the mapping is unavailable at match time. The matcher must not read `mapping.txt`; only the scorer does.
- **Shape similarity, not equality.** Use similarity of the opcode histogram and opcode n-grams instead of exact `shape` equality.
- **Graph features.** Callers and callees, mapped through framework/library references that R8 does not rename (`Landroid/…`, `Ljava/…`, kept library APIs), plus the existing string and call-context features.
- **Indexed queries.** Call-context computation is rebuilt as set-based SQL with indexes on `refs(kind, target)` and `refs(method_id, idx)`. Target: indexing plus feature extraction for a 50k-method app in under 5 minutes on a hosted runner.
- **DEX-only indexing for third-party code.** Third-party builds are disassembled with standalone baksmali (`com.android.tools.smali:smali-baksmali`, BSD-3-Clause, pinned by version and SHA-256) and indexed through a new DEX-only entry point (`index.build_dex`) that reads `smali*/` only: no manifest, no resources, no Apktool, no AAPT/AAPT2. The native binaries the P0-D gates cover never touch third-party code. The existing limits on file size, count and malformed input still apply.
- **Candidate filter.** After `L` normalisation, equal return type and parameter list stay a hard filter (conservative; keeps P5 unchanged). Spec-driven runs keep the operation precondition; P7 cases have no operation, so no precondition applies.
- **Configurable index limits.** `MAX_FILES` / `MAX_FILE_BYTES` become parameters. Defaults stay at today's values; the benchmark passes higher, explicit limits.
- **Unchanged rule:** accept only a unique best candidate above `MIN_SCORE` with a lead of at least `MIN_MARGIN`; otherwise reject.

### Baseline (Morphe-style fingerprint, our own implementation)

For each v_N method, auto-derive a fingerprint: return type and parameter types (obfuscated types normalised to `L`), exact access flags, and the method's string constants as a subset ("candidate contains all of these strings"), which is how Morphe-style fingerprints are written. Methods with no strings use return, parameters and flags only. Match in v_N+1 if and only if exactly one method satisfies all of them; otherwise `rejected`. This definition is fixed before calibration and not tuned afterwards. This reproduces the concept described in Morphe's public fingerprinting documentation; no Morphe code is used or copied (it is GPLv3 with Section 7 terms).

### Metrics and report

Per app, per version pair, per strategy (`dexora`, `baseline`, `pinned`):
- correct, wrong, rejected, `no_truth` (excluded), deleted-correctly-rejected
- matchable cases = cases whose truth exists in v_N+1; `deleted`, `changed` and `no_truth` are counted separately
- precision = correct / (correct + wrong)
- coverage = correct / matchable cases
- wrong-rate = wrong / (matchable + deleted cases)
- deleted-correctly-rejected rate = rejected / deleted cases
- runtime and peak memory

Report: `bench-report.json` (schema-validated) plus a short Markdown summary as a CI artifact; aggregate numbers are recorded in `docs/P7-BENCHMARK.md`. Two evaluation repeats on fresh runners, reading the same cached build outputs, must produce identical reports, as the existing benchmark already requires. This claims that Dexora's analysis is deterministic; it does not claim that third-party Gradle/R8 builds are byte-reproducible.

### Proposed go/no-go thresholds (evaluation set only)

| Metric | Target |
|---|---|
| Apps × tags in corpus | ≥ 5 × 3 |
| Dexora wrong-rate | ≤ 0.5% overall, and 0 on the `deleted` stratum |
| Dexora coverage | ≥ 80% |
| Versus baseline | Higher coverage at an equal or lower wrong-rate |
| Reproducibility | Identical reports across two evaluation repeats |

These are proposals for the owner to accept or change before evaluation runs. The indexing performance target (50k methods in under 5 minutes) is a design target, not a gate.

### P7-C — Live planner cost (separately gated)

Run the existing Claude planner (`dexora/plan.py`, `claude-opus-5-5`) on 10 requests against the fixture and record input/output tokens, cost and the context-reduction ratio (indexed context vs whole decoded tree). This needs an `ANTHROPIC_API_KEY` repository secret added by the owner, a spend cap the owner sets, and a manual `workflow_dispatch` trigger only. It never runs on push or PR.

## CI shape

- New workflow `bench.yml`. `synthetic` runs on push with path gates (`fixture-synth/**`, `bench/**`, `dexora/migrate.py`, `dexora/index.py`, `scripts/mutate-fixture.py`). `build-corpus` and `evaluate` run only on `workflow_dispatch`, never on `pull_request`.
- Isolation of third-party builds: `build-corpus` runs with `permissions: {}`, no secrets, a fresh hosted runner per app × tag, and its own cache-key prefix (`bench-corpus-<app>-<sha>-…`). It only writes the cache entry for its own app and tag, so a compromised build can at most corrupt that app's own result. `evaluate` restores the caches read-only, re-checks each restored DEX against the SHA-256 recorded at build time, and runs with `permissions: contents: read`.
- Jobs:
  - `synthetic`: P7-A, every relevant push.
  - `build-corpus`: matrix over app × tag, with cached outputs keyed by app commit SHA + JDK + wrapper checksum.
  - `evaluate`: runs twice, followed by `compare`.
- Every third-party action pinned by SHA, as now. Maven/Google downloads use the existing retry pattern.

## Testing

- Unit tests for: `mapping.txt` parsing (including inline and merge annotations), truth derivation and exclusions, type normalisation, the baseline matcher, report schema, and the sampler's determinism.
- P7-A variants form the matcher's regression suite: every mutation type must have a case with expected outcome `correct` or `rejected`, and no case may be `wrong`.
- The existing 92 tests and P0–P6 CI stay green; no existing assertion is relaxed.

## Risks

- R8 class merging and outlining make truth ambiguous. Those cases are excluded and counted; if the excluded share is above 20% for an app, the app is replaced.
- Real builds break (Gradle/AGP drift, network). Tags are pinned, outputs cached, and failures recorded.
- CI minutes: about 15 builds × up to 20 minutes, once and then cached; evaluation should take minutes.
- Licence: no binaries are distributed, so GPL distribution obligations are not triggered. Reports contain method identifiers and string-feature counts, not code. This is an engineering judgement, not legal advice; it can be reviewed together with the existing P0-D legal-review gate.

## Delivery order

1. P7-A: fixture R8 build, mutation generator, truth from the mutation log, matcher hardening (type normalisation, similarity, indexed SQL), baseline, report. Separate PR.
2. P7-B: corpus selection script, build matrix and cache, `mapping.txt` truth, sampler, evaluation and repeat comparison. Separate PR.
3. Owner review of calibration results, then lock thresholds, then run the evaluation set and record results in `docs/P7-BENCHMARK.md`.
4. P7-C only after the owner adds the key and sets a spend cap.

## Left to the builder

Exact mutation operators' implementation, opcode n-gram size, feature weights (tuned on calibration pairs only), sample sizes within the stated caps, and the report's Markdown layout.
