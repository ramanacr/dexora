# P7 — Real-world matcher benchmark

Status: P7-A (synthetic mutation suite) implemented and gated. P7-B (real corpus) and P7-C (live planner cost)
follow. Design: `docs/superpowers/specs/2026-12-17-p7-benchmark-design.md`. Plan:
`docs/superpowers/plans/2026-12-17-p7-benchmark.md`.

## What is measured

The question P7 answers: given a method in one obfuscated release, does Dexora find the *same* method in the
next obfuscated release, and does it refuse when the method is gone? "Same" is decided mechanically: two methods
are the same when their original identity (class + name + descriptor, de-obfuscated through R8's `mapping.txt`)
is equal. The matcher never reads `mapping.txt`; only the scorer does.

Three strategies answer every case:

| Strategy | What it does |
|---|---|
| `dexora` | `migrate.match_method`: hard filter on the obfuscation-normalised signature, then a unique best score (opcode histogram and 3-grams, strings, call-site context, framework API callees, numeric literals) of at least 0.5, leading by at least 0.25, whose identity evidence (strings, call context, literals) also agrees at 0.5 or more when either side has any |
| `baseline` | A Morphe-style fingerprint, our own implementation: normalised return and parameters, exact access flags, string constants as a subset; matches only if exactly one method fits. Fixed before calibration, never tuned |
| `pinned` | The identical obfuscated member, as a hard-coded patch would use |

Outcomes per case: `correct`, `wrong`, `rejected`; for methods whose signature changed or that were deleted, the
right answer is a rejection (`deleted_rejected`) and any match is wrong (`wrong_deleted`).
Metrics use the spec's formulas: precision = correct / (correct + wrong); coverage = correct / matchable;
wrong-rate = wrong / (matchable + deleted); deleted-rejected rate = deleted_rejected / deleted. A metric with a
zero denominator is `null`, and a `null` gate metric fails closed.

## P7-A — synthetic mutation suite

Project-owned code only; no third-party code is involved.

- `fixture-synth/src`: 67 plain Java classes (48 services with 183 static methods, 12 models, 6 utilities, `Main`)
  generated once by `scripts/gen-synth.py` (seed 7) and committed. Call chains, string-using and string-free
  methods, overloads, look-alike pairs, and model types that escape so R8 keeps them.
- `dexora/bench/mutate.py`: ten operators applied to the Java source with an exact log: `rename_method`,
  `rename_class`, `move_method`, `extract_helper`, `inline_call`, `reorder`, `add_decoy`,
  `change_unrelated_string`, `retype_param_obfuscated`, `add_param`. `add_param` changes the signature, so the
  right answer is a rejection; every other operator keeps the method findable, and a decoy must never be returned.
- `dexora/bench/r8.py`: `javac --release 8` + R8 (`d8.jar` of build-tools 35.0.0) in release mode, then the pinned
  standalone baksmali (`bench/tools.json`, SHA-256 verified, fail closed). `index.build_dex` indexes the DEX only;
  Apktool and AAPT are never run.
- `python -m dexora.bench.run synthetic`: v0 plus 24 variants × 3 mutations on a seed-derived schedule that covers
  every operator. Gate: Dexora gives 0 wrong answers, and every operator yields at least one scored case.
- CI: `.github/workflows/bench.yml`, job `synthetic`, on pushes that touch the benchmark or the matcher. Only
  `synthetic-report.json` and `synthetic-report.md` are uploaded.

### Results

Local run (R8 8.6.2-dev from build-tools 35.0.0, platform 35, JDK 21 `javac`), seed 7, 72 mutations of which
72 scored (64 matchable, 8 signature changes):

| Strategy | Correct | Wrong | Rejected | Signature change rejected | Precision | Coverage | Wrong-rate |
|---|---|---|---|---|---|---|---|
| dexora | 60 | 0 | 4 | 8/8 | 100% | 93.75% | 0% |
| baseline | 41 | 1 | 23 | 7/8 | 97.62% | 64.06% | 1.39% |
| pinned | 51 | 0 | 13 | 8/8 | 100% | 79.69% | 0% |

Gate: **GO** (0 wrong, all ten operators scored).

CI run [50067793573](https://github.com/ramanacr/dexora/actions/runs/50067793573) at `3fbe1c8` (ubuntu-24.04,
same SDK tools): artifact `dexora-p7-synthetic` (id 17123596297, zip SHA-256
`55774015f5ee43cb484e8066f602c209c6cc4b00d3919de903ccc63123953c99`) reports verdict **GO**, no failed gates, 24
pairs, and counts identical to the local table above for all three strategies (154.8 s, peak RSS 35 MB).

Per operator, Dexora rejects 3 of 7 `add_decoy` cases (an exact copy elsewhere is a tie, so it refuses rather than
guess) and 1 `inline_call` case; the baseline loses every `change_unrelated_string` case (its string subset breaks)
and wrongly matches one signature change.

Caveat on `pinned`: R8 names members deterministically, so after a few local edits most obfuscated names happen
to stay the same. The real corpus, with months of changes between tags, is where pinning is expected to break.

### Findings that changed the code

1. **R8 class-merging frames.** R8 8.6/8.7 horizontal class merging moves each method under a synthesized
   wrapper frame of the same name (original line 0), and puts the residual signature only on that wrapper's
   first line. Read naively, every merged method looked inlined and fell out of the ground truth. `mapping.parse`
   now collapses such wrappers and propagates residual signatures across a method's line ranges. Check: all 183
   service methods map to a member that exists in the baksmali index (183/183).
2. **Absent evidence was scored as agreement.** Two methods with no strings and no call context scored 1.0 on
   each of those features, which let a signature-changed method match an unrelated look-alike (the one `wrong`
   in the first run). The generic score now averages only over features present on at least one side.
3. **Constants identify template-like code.** A numeric-literal multiset (`0x7f……` resource IDs excluded, since
   they shift between releases) and an identity-agreement rule (strings, call context and literals must agree at
   `MIN_SCORE` when present) separate look-alikes that share shape and API calls. `MIN_SCORE` and `MIN_MARGIN`
   are unchanged, and the P5 benchmark is unchanged (fingerprint 7/0/0, selector 5/0/2, pinned 2/0/5).

These are fixes to the matcher's rules, not to thresholds; the evaluation pairs of P7-B have not been seen.

## P7-B — real corpus builds

- Corpus: `bench/corpus.json`, 6 apps × 4 tags: Fossify Calendar, Fossify File Manager, Fossify Gallery, Tusky,
  MaterialFiles (GPL-3.0) and Markor (Apache-2.0). Each tag is pinned by full commit SHA and the SHA-256 of that
  tag's `gradle-wrapper.jar`. Three of the six share Fossify's code base; that is a known limit on diversity.
- Excluded after survey: Etar (release build does not minify); Catima, NewPipe and Aegis (their R8 rules say
  `-dontobfuscate`, so releases keep original names and a tag pair would not test re-obfuscation; found when the
  first trial build produced no `mapping.txt`); AntennaPod (3.11.0–3.12.0 have `-dontobfuscate` in
  `app/proguard.cfg`, caught by the CI check on the full tree); Trail Sense (all four builds produced no `mapping.txt`: renaming is
  switched off outside its own rules files). Patching their rules was rejected: the corpus measures releases as
  upstream builds them.
- Pairs: consecutive tags per app. The first pair of each app is calibration (weights may be tuned there); the
  rest are evaluation pairs, the only ones the gates read.
- Selection rules, checked in CI before any build (`python -m dexora.bench.corpus check`): an allowed licence,
  release minification on, no `-dontobfuscate` in any rules file of the source tree, JVM-only sources, a
  committed Gradle wrapper. Rules inside dependencies cannot be checked statically; a build without a
  `mapping.txt` fails its cell.
- Builds: `.github/workflows/bench.yml` jobs `corpus-plan` and `build-corpus`, manual dispatch only.
  - Each cell fetches the app at its pinned commit with plain `git fetch` and no credentials, checks the wrapper
    jar hash, and runs only the R8 task (`:app:minify<Variant>WithR8`). No APK is packaged or signed.
  - `build-corpus` has `permissions: {}` and no secrets. The app's Gradle build is untrusted code on a shared
    runner: Dexora's own code is downloaded again after the build for collection, and collection refuses symlinks.
    This limits accidents; it is not a security boundary. The build runs with the runner's passwordless sudo
    in the job that later saves the cache, so a hostile build could alter its own collected files before they
    are hashed, and could write other cache keys in the dispatching ref's scope (other apps' corpus entries, and
    other workflows' caches such as the Maven cache). `corpus-plan` therefore refuses to run on `main`, whose
    caches every branch reads; dispatch the benchmark only on a feature branch.
  - Only `dex/classes*.dex`, `mapping.txt` and `source-methods.json` (declared methods, over-approximated from the
    Java/Kotlin sources) are kept, each SHA-256 recorded in `manifest.json`. They go to the Actions cache under
    `bench-corpus-<app>-<sha>-jdk<jdk>-<collector>-v1`, never to an artifact, and are re-verified on restore.
- Third-party code is indexed DEX-only via baksmali. Apktool and AAPT never process it.

### Calibration (first pair of each app only)

The matcher was changed only from what calibration pairs showed; no evaluation pair was run or read before
the matcher was frozen at the commit that records this section. Thresholds (`MIN_SCORE` 0.5, `MIN_MARGIN` 0.25)
and the hard gates are unchanged; `GENERIC_WEIGHTS` were not tuned.

| run | change | Dexora correct/wrong/rejected | coverage | wrong-rate | deleted rejected |
|---|---|---|---|---|---|
| 50083100264 | first real run | 1790/122/1133 | 61.11% | 3.66% | — |
| 50084188759 | surrogate fix, baksmali cached once; first truth rules | — | 63.66% | 2.45% | — |
| 50085282280 | truth: renumbered lambdas/anonymous classes, `$` names and library methods are `no_truth`; `deleted` needs the method in v1 source | 1826/6/1111 | 62.13% | 0.20% | 10/14 |
| 50093116137 | repeat of the previous run, per-feature evidence added | 1826/6/1111 (identical) | 62.13% | 0.20% | 10/14 |
| 50094591840 | anchor propagation: a tie is decided by the v2 class its v1 siblings confidently went to | 2120/8/817 | 72.13% | 0.27% | 8/14 |
| 50100743500 | truth: a vanished method whose class gained a same-descriptor newcomer is `no_truth`; Dexora drops an answer that matches back to a different v1 method (mutual best) | 2119/3/818 | 72.10% | 0.10% | 6/7 |
| 50102324162 | inside the anchored class, a unique compatible method with the same kept name (≥4 characters, or a constructor) decides | 2368/3/569 | 80.57% | 0.10% | 6/7 |

Baseline on the final calibration run: 1112/1/1827, coverage 37.84%. Pinned: 1260/12/1667, coverage 42.87%.

Known calibration residuals, not patched: `formatSizeThousand` in Fossify File Manager was removed and its job
taken over by the shared library's `formatSize` (another package, another name, near-identical body); Dexora and
the baseline both answer it, which the truth counts as a wrong answer on a deleted method. Two matchable wrongs
remain (`WindowInsetsAnimationCompat$Impl30.getAlpha` → a gesture listener's `getScaleFactor`, and a dav4jvm
`GroupMembership$Factory.create` → another factory). A rule for these single cases would be fitting to them.

### Evaluation result — NO-GO

Run [50103509608](https://github.com/ramanacr/dexora/actions/runs/50103509608), matcher frozen at `194df2c`,
12 evaluation pairs (6 apps × 2), each evaluated twice.

| strategy | correct | wrong | rejected | deleted rejected | precision | coverage | wrong-rate |
|---|---|---|---|---|---|---|---|
| dexora | 3848 | 21 | 1923 | 50/53 | 99.46% | 66.47% | 0.36% |
| baseline | 2025 | 25 | 3741 | 51/53 | 98.78% | 34.98% | 0.43% |
| pinned | 2115 | 38 | 3636 | 53/53 | 98.24% | 36.53% | 0.65% |

| gate | threshold | result | |
|---|---|---|---|
| corpus_size | ≥5 apps × ≥3 tags | 6 × 4 | pass |
| dexora_wrong_rate | ≤0.5% | 0.36% | pass |
| dexora_deleted_wrong | 0 | 3 | **fail** |
| dexora_coverage | ≥80% | 66.47% | **fail** |
| versus_baseline | more coverage at ≤ wrong-rate | 66.47% vs 34.98%, 0.36% vs 0.43% | pass |
| repeat | identical reports | identical except timing | pass |

**Verdict: NO-GO.** Thresholds are not relaxed and the matcher is not retuned on these pairs; doing either would
make the number meaningless.

What the evaluation shows (read after the freeze, for this record only):
- Dexora roughly doubles the baseline's coverage on every pair and has the lower wrong-rate in aggregate
  (0.36% vs 0.43%). Per pair it is not always lower: Markor v2.16.1 (0.84% vs 0.21%), Tusky v28.0 (0.40% vs
  0.20%) and MaterialFiles v1.7.4 (0.71% vs 0.47%) are higher. It does not reach 80%.
- Per-pair coverage spreads from 34.83% (MaterialFiles v1.7.4 → v1.7.5) to 93.60% (Markor v2.16.0 → v2.16.1).
  The calibration pairs (71–93%) were not representative of the harder evaluation pairs.
- Rejection causes on evaluation pairs: truth ranked below another candidate 837, no candidate passes the
  normalised-descriptor filter 764 (38 on calibration), best below score or margin 220, exact tie 98, mutual
  best withdrawn 4. The descriptor filter is the largest structural gap: when R8 changes a signature between
  releases (argument removal, class merging, a type kept in one release and renamed in the other), the true
  method is never a candidate.
- The 3 wrong answers on deleted methods are all in Tusky: two RecyclerView adapter methods
  (`NotificationsPagingAdapter.bindViewHolder`, `ConversationAdapter.onBindViewHolder`) and the
  `ComposeActivity$QueuedMedia` constructor.
- Known labelling error, found by the final review: at Tusky v28.0 `QueuedMedia` moved, unchanged, into
  `ComposeViewModel.kt`. Its descriptor names its own nested types, so it changed with the move, the exact
  `changed` test missed it and the method was labelled `deleted`. Dexora's answer is very likely the moved
  constructor. The truth rule is fixed afterwards (a method of a vanished class whose simple name reappears with
  the same method name is `no_truth`), but the spent pairs are not re-gated: the recorded verdict stands, and
  without this case it would still fail on coverage and on 2 deleted wrongs.

On the truth rules: the same-descriptor-newcomer rule applies to every strategy, but it removes cases where an
answering strategy can go wrong (Dexora, baseline) more than the pinned strategy, which only answers when a name
survives. On calibration it moved 7 `deleted` cases to `no_truth`, 6 of them Dexora's earlier wrong answers.

Any next attempt needs a new matcher change justified on calibration pairs and **new, unseen evaluation pairs**
(later tags), because these 12 have now been read. That is an owner decision.
