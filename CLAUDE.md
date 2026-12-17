# Dexora — Claude Code Project Handoff

Last updated: 2026-12-17
Repository: https://github.com/ramanacr/dexora
Active branch: `feature/p0-foundation`
Pull request: #1 — https://github.com/ramanacr/dexora/pull/1
Target branch: `main`
Latest substantive audit checkpoint before this handoff-only update: `6163f81a26a5bc7dee87073db9c9a5e53ec89f29` (re-query the actual branch head before acting)

## Role and decision authority

- The repository owner is the product owner and final decision maker.
- Work in this phase follows: Researcher → Architect → Implementer → Reviewer.
- The owner has authorised merging PR #1 after every P0 acceptance gate passes. This is merge permission, not permission to waive an unmet gate.
- Do not bypass branch protection, required reviews, CI, or merge queues.
- Do not begin P1 until the owner gives a separate GO.
- Ask the owner only when a decision or risk acceptance genuinely requires owner authority.

## Scope: P0 only

Dexora is an AI-assisted Android application intelligence project. P0 is a Python reference implementation for deterministic transformation of the project-owned Android fixture. It is not the planned .NET 10 product.

Hard boundaries:
- Only the project-owned fixture is in scope.
- No arbitrary third-party APKs, production use, production signing, personal devices, permission changes, integrity bypasses, or distribution of patched APKs.
- Never commit APKs, signing keys, credentials, or other secrets.
- Preserve the existing MIT license.
- Do not claim the current implementation is a security boundary for hostile APKs.
- Keep changes focused; do not weaken assertions to obtain green CI.
- Minimise model/context use: inspect targeted files, avoid repeating large outputs, and record durable findings here and in the relevant issue/docs.

## Current project state

PR #1 was merged into `main` on 2026-12-17 (merge commit `2311ebb62e38ecac973bf653456168e999d44da5`); issue #4 is closed as completed. The historical notes below describe the state before the merge. The latest substantive audit checkpoint before this handoff-only update is `6163f81a26a5bc7dee87073db9c9a5e53ec89f29`. Re-query GitHub before acting; this SHA and CI state may have changed.

Issues #2 and #3 were closed. Issue #4 remains open:
https://github.com/ramanacr/dexora/issues/4

Issue #4 title: **P0-D: Reproducibility and dependency audit**. Its acceptance includes clean repeatability, semantic comparison, exact dependency licence/tool provenance audit, and an owner GO/NO-GO before P1.

### Completed evidence (latest recorded in repository docs / PR)

- P0 fixture build, decode, transformation, rebuild, alignment, signing and dedicated API 35 emulator checks passed in prior CI.
- Clean-run semantic comparison passed; APK byte hashes are expected to differ because disposable signing keys/timestamps differ.
- Prior independent evidence review checked CI artifact hashes, semantic digests, runtime reports and UI dumps. The fixture reports 14 px original/control and 24 px patched, with the unchanged marker retained.
- Latest recorded head CI: two successful workflow runs, Android integration run 49700823166 and unit run 49700823128. PR description records 11 passing jobs across these workflows. Recheck latest head and all required checks before relying on this.
- 38 local tests were reported passing at the latest reviewed head.
- Apktool 2.12.1 JAR digest is pinned and enforced even outside CI.
- The 11 embedded prebuilt native/framework assets are checked against exact upstream Git blob identities.
- Embedded POM properties and notice text are captured; published Maven SBOM contains 29 components.
- A Guava advisory is present in the published Maven graph. The named affected classes were not found by name in the inspected shrunk JAR. This is a scoped applicability observation, not a security clearance.
- Maven CycloneDX/runtime graph is not equivalent to the exact shaded/optimized JAR inventory. An empty OSV response is not proof of safety.

Primary evidence document: `docs/P0-INTEGRATION.md`.
Audit implementation: `scripts/apktool-audit.py`.
Audit tests: `tests/test_dependency_audit.py`.

## Remaining P0-D work — do not silently waive

The latest recorded audit still needs a defensible final disposition for:
1. Native/static transitive dependencies and their exact licence/notice obligations for embedded AAPT/AAPT2/framework assets.
2. Any gaps between upstream source identity, binary build provenance, dependency closure and bundled notices.
3. Distribution-specific JDK and Android SDK/tool notices, while noting those tools are not redistributed by this project.
4. Any other blocking finding discovered during a fresh review of the exact current artifacts and pinned upstream sources.

### New native build-graph findings (16 December 2026)

- Current PR head before the latest documentation checkpoint: `18a2f2f5b75981c0983d693663e66f903d99ffdf`; unit 4/4 and Android integration 7/7 passed (11/11 total). The Android run is `49792081891`.
- AOSP Android 16 AAPT2 host build recipe declares static dependencies including libandroidfw, libutils, liblog, libcutils, libexpat, libziparchive, libpng, libbase, libprotobuf-cpp-full, libz, libbuildversion, libidmap2_policies and libc++_static. AAPT1 recipe also includes libexpat and other AOSP libraries. These are build-graph references, not proof of exact objects/versions linked into each prebuilt binary.
- AOSP Expat package metadata explicitly warns of special licensing conditions and instructs downstream users to consult package owners and opensource-licensing@google.com before depending on it. libpng metadata is mixed-license. See the new section in `docs/P0-INTEGRATION.md` for exact source links and disposition.
- Dexora downloads the pinned Apktool JAR into a temporary CI path and does not commit or upload the JAR/prebuilt AAPT assets. Current P0 therefore does not redistribute those binaries. This does not resolve the native binary's exact static-link closure or the Expat licensing question; keep P0-D open.

The current evidence shows source-file identity for the 11 embedded prebuilt assets and identifies AAPT2/framework upstream commits. It does not automatically prove every native transitive dependency, compiler/linker input, or complete binary provenance. Distinguish verified facts, reasonable inference, unknowns, and legal questions. Do not present this as legal advice or a clean bill of health.

Useful upstream references already recorded in `docs/P0-INTEGRATION.md`:
- Apktool v2.12.1 source/tag and build metadata.
- Android SDK terms.
- Smali v3.0.9 license.
- OSV advisory GHSA-xxph-c9ww-hj94 / CVE-2026-102554.

## Required workflow

1. Refresh PR #1, issue #4, branch head, changed files, reviews, branch protection/rulesets, and CI for the exact current head.
2. Read the relevant source and evidence before changing anything. Use the repository docs as the baseline, not as unquestioned truth.
3. For each audit claim, record: artifact/component, exact version/hash/source, evidence URL or CI artifact, licence/notice, provenance confidence, applicability, and unresolved limitation.
4. Prefer primary upstream source, release manifests, build scripts, checksums, package metadata and notices. Do not infer native transitive closure from the Maven graph.
5. Make the smallest defensible code/docs change. Add regression tests for changed audit logic. Do not fabricate missing upstream evidence.
6. Run focused tests first, then the full unit suite and relevant CI. Read actual results.
7. Update `docs/P0-INTEGRATION.md`, issue #4 and this handoff when material findings or decisions change.
8. Commit coherent checkpoints to `feature/p0-foundation`; never commit to `main`. Keep commits small and descriptive. Before each write, confirm the branch head has not moved; use expected-SHA/lease protection where available.
9. Recheck the exact PR head, required checks, review requirements and branch protection immediately before merge.
10. When every P0 gate is met, mark PR #1 ready and merge using the owner-authorised merge permission. Never bypass GitHub protections. Confirm the merged state and resulting commit from GitHub.
11. Stop after P0. P1 requires a separate owner GO.

## Context and checkpoint discipline

This file is the durable Claude Code handoff. Keep it current whenever an important decision, verified result, blocker, or next action changes. Do not dump full conversation history here; preserve concise facts, evidence links, commit SHAs, and unresolved questions.

Commit cadence:
- Commit this handoff together with the first meaningful repository checkpoint.
- After each material audit milestone or decision, update this file and commit it with the related evidence/code change.
- If a long investigation produces no code change, update the relevant documentation/issue and commit a documentation-only checkpoint when it adds durable value.
- Before ending a session, record exact branch/head SHA, tests actually run, outcomes, files changed, remaining blockers, and the single next action.
- Never claim background monitoring or work is running unless an actual automation/job was configured and verified.

## Current next action

**P0–P6 are implemented and merged. P7-A (synthetic) is GO; P7-B (real corpus) is NO-GO on its first evaluation — see the P7-B result section at the end. P7-C waits for the owner's API key and spend cap** — see the P7 section at the end and `docs/superpowers/plans/2026-12-17-p7-benchmark.md`. Do not start new scope (e.g. the .NET 10 product, third-party APKs, redistribution) without a separate owner decision. The P0-D gates below remain binding before any redistribution, production use or untrusted input.

## CI trigger efficiency

- Both workflows run on pushes to branches and on pull-request opened/reopened/ready-for-review events targeting main. They do not use pull_request synchronize; each subsequent branch update is handled by its push event.
- The lightweight changes job compares the push before-SHA to the pushed head, or the PR base-SHA to head when the PR is first opened. This avoids the whole-PR three-dot path-filter behavior that caused docs-only commits to retrigger full CI.
- Unit-relevant paths: `dexora/**`, `fixture/**`, `tests/**`, `scripts/**`, and `.github/workflows/unit.yml`.
- Android-relevant paths: `dexora/**`, `fixture/**`, `tests/**`, `scripts/**`, and `.github/workflows/android.yml`.
- For docs-only pushes, the small changes job still runs and passes; the expensive unit matrix and Android build/emulator jobs are skipped. Do not claim the workflow itself is absent.
- Keep `workflow_dispatch` as an explicit full run. A workflow-file change itself must trigger the corresponding pipeline.
- Verify this behavior from actual workflow jobs after a docs-only checkpoint. Do not skip tests for code, test, fixture, script or relevant workflow changes.

## Handoff checkpoint — 17 December 2026

### Exact repository state

- Repository: https://github.com/ramanacr/dexora
- Active working branch: `feature/p0-foundation` (all P0 changes belong here; do not commit to `main`).
- PR #1: https://github.com/ramanacr/dexora/pull/1 — open, draft, base `main`.
- Branch HEAD immediately before this final handoff pointer update: `29d6af2168b43aa101be8ce6af25219d2a80ae0b`. This handoff refresh was committed as `29d6af2168b43aa101be8ce6af25219d2a80ae0b`. The final handoff pointer update is a subsequent documentation-only commit. Re-query GitHub for the exact current branch HEAD before making any changes; never rely on a SHA copied from an earlier session.
- That HEAD commit changes only this handoff file. The workflow definitions and P0 audit work are already committed on this branch.
- PR is reported mergeable, but it is not merged. No reviews or inline review threads are recorded.
- Issue #4 remains open: https://github.com/ramanacr/dexora/issues/4.

### CI path-gate verification

At HEAD `7fd4372895f296eb4138ee9401bd9369bfd031fc`, both push-triggered workflows completed successfully:

- Android integration run [49793405497](https://github.com/ramanacr/dexora/actions/runs/49793405497): `changes` succeeded; `dependency-evidence`, `static`, `compare-static`, `runtime` and `compare-runtime` were skipped.
- Unit run [49793405452](https://github.com/ramanacr/dexora/actions/runs/49793405452): `changes` succeeded; `core` was skipped.

This is direct evidence that this docs-only push runs the lightweight gate and skips the expensive test/build/emulator jobs. It is not a fresh code test. The last recorded full code validation remains commit `9870d94ed513d77de7c48610a7648a2b399a6c3f`: 11/11 jobs passed (unit 4/4, Android integration 7/7). Re-run full CI for any subsequent code, test, fixture, script or workflow change.

### Current audit disposition

- P0 fixture implementation and repeatability checks have passed on the previously validated code head.
- The latest native audit is documented in `docs/P0-INTEGRATION.md` and in issue #4 comments.
- AOSP Android 16 AAPT2 host build recipe declares static dependencies including libandroidfw, libutils, liblog, libcutils, libexpat, libziparchive, libpng, libbase, libprotobuf-cpp-full, libz, libbuildversion, libidmap2_policies and libc++_static. AAPT1 also has native dependencies including libexpat.
- AOSP Expat package metadata explicitly flags special licensing conditions and directs downstream users to consult package owners and opensource-licensing@google.com. libpng metadata lists mixed license kinds.
- These recipes are not proof of the exact objects/versions statically linked into the packaged executables. The upstream binary source identity checks do not provide a complete per-binary SBOM, reproducible build record or linker/toolchain attestation.
- The pinned Apktool JAR and embedded AAPT/framework binaries are downloaded to temporary CI storage; they are not committed or uploaded by the current P0 workflow. This is a current-scope non-redistribution fact, not a final legal determination.
- Exact native static-link component/version/notice closure and the Expat licensing disposition remain unresolved. P0-D is NOT closed. Keep PR #1 draft; do not merge or start P1.

### Next action for Claude Code

Continue P0-D only. First inspect the exact current files and issue comments, then seek primary-source evidence and a defensible licensing disposition for Expat and the mixed-license native dependencies. Build a per-asset table for AAPT1, each AAPT2 platform binary and framework assets: path, hash, upstream source/tag/commit, build recipe, declared dependencies, available notices, exact binary provenance confidence, use in the P0 workflow, and unresolved items. Do not invent exact transitive versions from a source build recipe. If a legal interpretation is required, identify the question and evidence for qualified counsel rather than claiming a legal clearance.

When complete, update `docs/P0-INTEGRATION.md`, issue #4 and this handoff; run focused tests, full unit tests and relevant CI; inspect artifacts; then re-evaluate P0-D. Do not mark the issue complete or merge until the audit gate has a defensible disposition. Owner has already authorised merge after all gates pass; no need to ask again. P1 still requires a separate owner GO.

### Session verification record

- Tests run in this handoff checkpoint: none locally; this was a documentation-only change.
- CI actually run at the pre-handoff HEAD: two workflow runs listed above; lightweight gates passed and heavy jobs were skipped.
- Latest full code CI evidence: 11/11 passed at `9870d94`, as recorded in the existing issue history and PR description.
- Files to update next: primarily `docs/P0-INTEGRATION.md`, issue #4, and this `CLAUDE.md`.

## Native audit checkpoint — 17 December 2026

- Start head: `b8b1339` (docs-only; changes gates green, PR #1 draft, mergeable/clean, no reviews). Branch protection/rulesets API returns 403 to this integration; required checks could not be read directly.
- New audit: `native_fingerprints()` in `scripts/apktool-audit.py` reads the 10 AAPT binaries' bytes (no extraction/execution) and fails closed unless embedded Expat/libpng/zlib/clang/runtime markers match. Two regression tests added; local suite 40/40 on Python 3.13.
- Verified facts: P0 executes only `prebuilt/linux/aapt2_64` (via `apktool b`); framework jar is data-only. aapt2 family embeds Expat 2.6.4, libpng 1.6.44, Chromium zlib 1.3.0.1, clang 20; aapt1 family Expat 2.5.0, libpng 1.6.39, zlib 1.2.13, clang 17. Linux binaries statically link Ubuntu eglibc; Windows use mingw-w64; macOS link only libSystem.
- Expat: AOSP "special licensing" flag is due to GFDL documentation (`doc/xmlwf.xml`); compiled sources are MIT. Resolved for P0 (no redistribution).
- Unknown/bounded: exact fork commit for the Jul 2025 AAPT2 binaries (no matching public branch in iBotPeaches/platform_frameworks_base; versions also differ from android-16.0.0_r3). Full static-link closure not publicly obtainable.
- Deferred gates (before redistribution/production/untrusted input): static glibc LGPL relinking, full NOTICE bundle, legal review, native advisories (OSV: Expat 2.6.4 → 40, libpng 1.6.44 → 13 records).
- Recommendation: GO for P0 closure with those gates binding. **Owner GO received 17 Dec 2026 ("GO for P0-D, gates binding").**
- Push fixed by owner; `666d115` and `5c61c96` pushed (lease on `b8b1339`).
- Full CI at `5c61c96`: unit run 50022498786 (changes + 4 core jobs) success; Android integration run 50022498787 attempt 2 success, 8/8 jobs. Attempt 1 `dependency-evidence` failed only because Maven Central returned HTTP 429 while resolving maven-dependency-plugin; the failed job was re-run unchanged and passed.
- Evidence artifact 17099929346 (SHA-256 70d07904d4b3bd4f93d574c3d8d05f0b690014aefad4a5a77deb4e34ec53721c, independently matched): `native-fingerprints.json` MATCH for all 10 AAPT binaries, `prebuilt-source-match.json` MATCH, OSV 29 components, only Guava GHSA-xxph-c9ww-hj94 (unchanged). Runtime artifact 17101461147 reports 14/14/24 actual px = expected.

## P0 closure — 17 December 2026

- PR #1 merged into `main` at 2026-12-17T09:47:34Z as merge commit `2311ebb62e38ecac973bf653456168e999d44da5` (head `e71b6c1`, merged with an exact-head guard after the head, mergeability and check runs were re-checked).
- Final CI on `e71b6c1`: full `ready_for_review` runs passed, Android integration 50023602827 (8/8) and unit 50023602764 (5/5). Code validation at `5c61c96`: unit 50022498786 and Android 50022498787 (attempt 2 after a Maven Central HTTP 429).
- Issue #4 closed as completed with the evidence: https://github.com/ramanacr/dexora/issues/4#issuecomment-7801937779
- Owner decision: GO for P0-D with these gates binding before any redistribution, production use or untrusted input: static glibc LGPL relinking, full NOTICE bundle, legal review, native advisories (Expat/libpng in the AAPT binaries).
- P1 has not started. It requires a separate owner GO.

## P1–P6 implementation — 17 December 2026

Owner gave GO for P1, then "Continue with all phases till its completion" and "keep merging P3 through P6 as CI passes". Stayed in the dependency-free Python reference (the verified Android harness is Python); a .NET port remains a separate decision. Each phase went through its own branch, draft PR, full CI (unit 5 jobs, Android integration 8 jobs incl. two clean emulator repeats) and a merge guarded on the exact head commit.

- P1 SQLite index (`dexora/index.py`, docs/P1-INDEX.md): PR #6, merged `7a2bbcc`. Real decoded fixture snapshot in `tests/data/fixture-decoded/` (from CI run 50026488483).
- P2 semantic transformations (`dexora/transform.py`, `specs/p0-fixture.json`, docs/P2-TRANSFORM.md): PR #7, merged `c13633d`.
- P3 plans with hash-bound human approval (`dexora/plan.py`, docs/P3-PLAN.md): PR #8, merged `d3d8b3d`. Offline planner in CI; optional Claude planner (lazy `anthropic` import, `claude-opus-5-5`, structured output, refusal fallbacks), tested with a fake client only — no API calls in CI.
- P4 regression matrix (`specs/regression`, `specs/rejected`, `--matrix`, docs/P4-REGRESSION.md): PR #9, merged `9920d58`. CI finding: a P2 rewrite of strings.xml is re-encoded by Apktool, so the rebuilt index is compared semantically (`pipeline.rebuild_equivalent`), not by raw digest.
- P5 migration benchmark (`fixture-v2/`, `dexora/migrate.py`, `specs/benchmark`, `--benchmark`, docs/P5-MIGRATION.md): PR #10, merged `dfbf57a`. Real-tree results (both repeats identical): fingerprint 7/0/0 correct/wrong/rejected, selector 5/0/2, pinned 2/0/5. Gate: zero wrong resolutions for every strategy and full fingerprint coverage; emulator checks the decoy "BETA: OFF" stays untouched.
- P6 `dexora` CLI, `pyproject.toml` (no runtime deps), stdio MCP server with no approve tool and root-confined paths (`dexora/mcp.py`, docs/P6-CLI-MCP.md): PR #11, merged `e48a8ab` (head `31ef846`; unit run 50034745094 and Android integration run 50034744934 passed).
- Maven Central HTTP 429 rate limiting failed `dependency-evidence` three times; fixed in `bd5e634` (merged with P2) by caching `~/.m2/repository`, 8 resolver retries at 15 s and a 25-minute timeout. Audit logic and pins unchanged.
- Exact merge commits and final CI run IDs are recorded on each PR. Re-query GitHub before acting.

## Repository housekeeping — 17 December 2026

- "Automatically delete head branches" is enabled (`delete_branch_on_merge: true`, verified via the repos API). Merged PR branches are deleted by GitHub; do not expect them to persist after merge.
- All earlier merged branches (`feature/p0-foundation`, `feature/p1-index` … `feature/p6-cli-mcp`, `claude/affectionate-davinci-0sy8oo`) were deleted by the owner after verifying each was contained in `main`; `main` was the only remaining branch.
- The Claude Code cloud session's GitHub proxy refuses branch deletion and repository-settings writes (HTTP 403); the owner performs those.
- The owner's local `gh` has two accounts. Settings writes on this repository must run as the owner account `ramanacr` (admin); the other account gets HTTP 404. Before giving the owner a `gh` write command, have them check `gh auth status` and, if needed, run `gh auth switch --hostname github.com --user ramanacr`.

## P7 — owner decisions, 17 December 2026

- Origin: ChatGPT's point 9 (an AI-assisted successor to Morphe that discovers, creates, validates and maintains patches). P0–P6 proved the pipeline on one fixture; P7 measures the core claim (finding the same method in a re-obfuscated release) on real code.
- Owner accepted option 1 (open-source apps built from source with R8, ground truth from `mapping.txt`) with option 3 (synthetic mutation suite) first, then: "build all of P7 with hard gates"; execution: native (inline) per the plan.
- Scope widening, P7 only (verbatim from the design): "Open-source apps whose licence permits it, built by Dexora from their public source in CI, for analysis only. No APKs, DEX, decoded trees or index databases of those apps are committed, uploaded as artifacts, or published. Only reports are published: aggregate metrics, plus per-case method identifiers and match outcomes." All other hard boundaries above still apply.
- P0-D gates: owner agreed they do not block P7-B, because third-party code is indexed DEX-only via baksmali and Apktool/AAPT never process it.
- Hard gates (evaluation pairs only): ≥5 apps × ≥3 tags; Dexora wrong-rate ≤0.5% and 0 on deleted cases; coverage ≥80%; beats the Morphe-style baseline on coverage at equal or lower wrong-rate; identical reports across two evaluation repeats. Synthetic gate: 0 wrong. A failed gate is recorded as NO-GO; thresholds are never relaxed and weights are tuned on calibration pairs only.
- P7-C (live Claude planner cost) runs only after the owner adds an `ANTHROPIC_API_KEY` repository secret and sets a spend cap.
- Design: `docs/superpowers/specs/2026-12-17-p7-benchmark-design.md`. Plan: `docs/superpowers/plans/2026-12-17-p7-benchmark.md`. Design PR: #15.

## P7-B result — 17 December 2026

- P7-A merged in PR #16 (`a20c9a3`); synthetic gate GO (CI run 50067793573).
- P7-B (PR #17): 6 apps × 4 tags built from source by R8 in CI (`bench/corpus.json`); only reports are published.
- Matcher changes were driven by calibration pairs only (anchor propagation, mutual best, kept names inside the
  anchored class; truth rules for compiler-made and ambiguous methods). Thresholds were never changed.
  Final calibration run 50102324162: coverage 80.57%, wrong-rate 0.10%.
- Gated evaluation run 50103509608 (matcher frozen at `194df2c`): **NO-GO**. Coverage 66.47% (gate ≥80%),
  3 wrong answers on deleted methods (gate 0; one is a known labelling error, a moved class). Wrong-rate 0.36%
  (baseline 0.43%), coverage 66.47% vs baseline 34.98%, and both repeats are identical. Details: `docs/P7-BENCHMARK.md`, "Evaluation result — NO-GO".
- Largest gap: 764 evaluation cases where R8 changed the signature, so the descriptor filter drops the truth.
- Never dispatch `bench.yml` on `main` (untrusted builds can write caches in the dispatching ref's scope);
  `corpus-plan` refuses it.
- These 12 evaluation pairs are now spent. A further attempt needs a calibration-justified matcher change and
  new, unseen evaluation pairs (later tags); that requires an owner decision. Do not retune on the spent pairs
  or relax a gate.
