# P7 Real-World Matcher Benchmark Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Measure Dexora's cross-version method matcher on R8-obfuscated code, first on a synthetic mutation suite and then on real open-source apps built from source, against a Morphe-style baseline. Results gate on hard thresholds.

**Architecture:** A new `dexora/bench/` package provides these pieces:
- R8 build wrapper, `mapping.txt` parser, ground-truth derivation, mutation generator, baseline matcher, sampler, metrics and gates.
- A generic, op-free matcher entry point added to `dexora/migrate.py`.
- A DEX-only index entry point added to `dexora/index.py`, fed by standalone baksmali.
- A new `.github/workflows/bench.yml` that runs `synthetic` on push, and runs `build-corpus` → `evaluate` ×2 → `compare` only on `workflow_dispatch`.

**Tech Stack:** Python 3.11+ standard library only (unittest, sqlite3). Android build-tools 35.0.0 `d8.jar` (contains `com.android.tools.r8.R8`). javac `--release 8`. Standalone baksmali (`com.android.tools.smali:smali-baksmali`, BSD-3-Clause). Each app's own Gradle wrapper. GitHub Actions with SHA-pinned actions.

**Spec:** `docs/superpowers/specs/2026-12-17-p7-benchmark-design.md`

## Global Constraints

- Owner decisions (17 Dec 2026): build all of P7; the thresholds are **hard gates**; the P0-D gates do not block P7-B, because Apktool/AAPT never process third-party code.
- No APK, DEX, decoded tree or index DB of a third-party app is committed, uploaded as an artifact or published. Only reports are published. Build outputs live only in the runner workspace and the Actions cache.
- Third-party code is indexed DEX-only via baksmali. Apktool and AAPT/AAPT2 are never run on it.
- `fixture/` and `fixture-v2/` builds, selectors and emulator assertions are unchanged. The P5 benchmark stays fingerprint 7/0/0, selector 5/0/2, pinned 2/0/5.
- Python stdlib only, no runtime dependencies (`pyproject.toml` `dependencies = []` stays).
- No existing test or assertion is weakened. All existing tests and P0–P6 CI stay green.
- Every third-party action is pinned by commit SHA. Every downloaded tool is pinned by version and SHA-256.
- `build-corpus` uses `permissions: {}` and no secrets. `evaluate` uses `permissions: contents: read`. Corpus jobs never run on `pull_request`.
- Hard gates (evaluation pairs only):

  | Gate | Threshold |
  |---|---|
  | Corpus size | ≥ 5 apps × ≥ 3 tags |
  | Dexora wrong-rate | ≤ 0.005, and 0 wrong on `deleted` cases |
  | Dexora coverage | ≥ 0.80 |
  | Versus baseline | Dexora coverage > baseline coverage, and Dexora wrong-rate ≤ baseline wrong-rate |
  | Repeat | The two evaluate reports are byte-identical |

- Synthetic gate (P7-A): 0 `wrong` across every mutation case, and every mutation operator yields at least one case.
- Commits are authored by `ramanacr <ramana1015@gmail.com>` with the session trailers. Each sub-phase gets its own branch, draft PR and full CI, and is merged only with the exact head guarded.

## Review Focus

- **Kotlin output** (`$Companion`, `$WhenMappings`, `access$…`, `lambda$…`, `-$$ExternalSynthetic…`, `$default` bridges): excluded from the sample as `no_truth`, never scored. Test: `test_truth_excludes_kotlin_synthetics` (Task 3).
- **`mapping.txt` from current R8**: `#` JSON metadata lines (`# {"id":"sourceFile",…}`), residual-signature comments, inline frames with line ranges (`1:3:void a():10:12 -> b`) and outline/merge annotations all parse without error. Test: `test_parse_r8_metadata_and_inline_frames` (Task 3).
- **Multidex baksmali output** (`out/classes`, `out/classes2`, …): all directories are indexed, and a class defined twice across them is rejected. Test: `test_build_dex_multidex_and_duplicate_class` (Task 2).
- **Empty strata** (a pair with zero `deleted` or zero matchable cases): metrics are `null` (not a crash and not 0), and gates evaluate on the aggregate. Test: `test_metrics_empty_strata_are_null` (Task 6).
- **Non-ASCII and escaped strings in smali** (`\u…`, quotes): string features compare unescaped text, the same in both versions. Test: `test_dex_index_unicode_strings` (Task 2).

---

### Task 1: Record owner decisions and land the design

**Files:**
- Modify: `docs/superpowers/specs/2026-12-17-p7-benchmark-design.md` (status line: approved, hard gates; scope change confirmed; P0-D interpretation agreed)
- Modify: `CLAUDE.md` (new section "P7 — owner decisions, 17 December 2026": scope widening text verbatim from the spec, hard gates, P0-D interpretation, next action)
- Modify: `docs/ARCHITECTURE.md` (one line: P7 approved, in progress)

- [ ] **Step 1:** Make the edits. Use the spec's scope paragraph verbatim in `CLAUDE.md`.
- [ ] **Step 2:** Commit, push, mark PR #15 ready, wait for CI to pass, merge with the exact head guarded (the owner authorised building P7).

### Task 2: DEX-only index entry point and configurable limits

**Files:**
- Modify: `dexora/index.py`
- Test: `tests/test_index_dex.py`
- Create: `tests/data/dex-smali/` (two small baksmali-style trees: `classes/` and `classes2/`, hand-written smali)

**Interfaces:**
- Produces: `index.build_dex(smali_root: Path, db_path: Path, *, max_files: int = MAX_FILES, max_file_bytes: int = MAX_FILE_BYTES) -> str` (returns the canonical digest).
  - Indexes every `*.smali` under `smali_root` into the same schema.
  - The `app` row is `('<dex>', None, None, None, None, None)`.
  - No manifest, resources or `apktool.yml`.
  - `meta.kind = 'dex'`.
- Produces: `index.build(decoded, db_path, *, max_files=MAX_FILES, max_file_bytes=MAX_FILE_BYTES)`, same signature as today plus keyword limits; defaults unchanged.
- Produces: an index `CREATE INDEX refs_method ON refs(method_id, idx)` added to `SCHEMA`. Bump `SCHEMA_VERSION` to 2, and update any test that pins the schema version.

- [ ] **Step 1:** Write the failing tests:
  - `test_build_dex_indexes_methods_and_refs`: the method count equals the handwritten count, and an invoke ref target exists.
  - `test_build_dex_multidex_and_duplicate_class`: a class in both `classes/` and `classes2/` raises `IndexError_`.
  - `test_dex_index_unicode_strings`: a `const-string "caf\u00e9"` ref is stored as `café`.
  - `test_build_dex_limits`: `max_files=1` raises.
  - `test_build_defaults_unchanged`: `index.build` on `tests/data/fixture-decoded` gives the same `fixture_facts` as before.
- [ ] **Step 2:** Run `python -m unittest tests.test_index_dex -v`. Expected: FAIL with `AttributeError: build_dex`.
- [ ] **Step 3:** Implement `build_dex`, reusing `parse_smali`, `_files` (with the limits passed through) and the method/ref insertion loop. Factor that loop out of `build` into `_insert_code(con, methods_all, id_by_res)` so both entry points share it.
- [ ] **Step 4:** Run `python -m unittest discover -s tests -v`. Expected: all pass, including the existing index, transform and migrate tests (the P5 numbers are unchanged).
- [ ] **Step 5:** Commit `index: DEX-only entry point, configurable limits, refs(method_id, idx) index`.

### Task 3: R8 `mapping.txt` parser and ground truth

**Files:**
- Create: `dexora/bench/__init__.py`, `dexora/bench/mapping.py`, `dexora/bench/truth.py`
- Test: `tests/test_bench_mapping.py`
- Create: `tests/data/r8/mapping-v1.txt`, `tests/data/r8/mapping-v2.txt` (hand-written, covering inline frames, metadata comments, merged classes and Kotlin synthetics)

**Interfaces:**
- Produces: `mapping.parse(text: str) -> Mapping`, a dataclass with:
  - `classes: dict[str, str]` mapping the original dotted name to the obfuscated dotted name;
  - `methods: list[MethodMap]`.
- `MethodMap(orig_class: str, orig_name: str, orig_desc: str, obf_class: str, obf_name: str, inlined: bool)`. Descriptors are in smali form (`(ILjava/lang/String;)V`), converted from R8's Java-form signature.
- Produces: `truth.label_pair(m1: Mapping, m2: Mapping, src2_methods: set[tuple[str, str]] | None) -> dict[str, Label]`.
  - Keyed by the obfuscated v1 member `Lobf/Cls;->name(desc)`.
  - `Label(kind: Literal['matchable','deleted','changed','no_truth'], v2_member: str | None)`.
  - `src2_methods` is the set of (original dotted class, method name) pairs parsed from the v2 source tree (Task 7). When it is `None`, every absent method becomes `no_truth` (used in P7-A, where the mutation log decides instead).
- Produces: `truth.is_synthetic(orig_class: str, orig_name: str) -> bool`.

The rules come from the spec's "Ground truth from `mapping.txt`" section. Identity is the original class + name + descriptor.
- Methods that are synthetic, or whose identity occurs more than once in either version, are `no_truth`.
- Methods with the same class and name but a different descriptor or class are `changed`.
- Methods absent from `m2` (including inline frames) and absent from `src2_methods` are `deleted`.
- Methods that are in `src2_methods` but not in the DEX of v2 are `no_truth`.

- [ ] **Step 1:** Write the failing tests:
  - `test_parse_r8_metadata_and_inline_frames`: no error; the inlined method has `inlined=True`.
  - `test_descriptor_conversion`: `int foo(java.lang.String[],long)` → `([Ljava/lang/String;J)I`.
  - `test_label_matchable`, `test_label_changed_signature`, `test_label_deleted_needs_source_absence`, `test_label_inlined_but_in_source_is_no_truth`, `test_label_duplicate_identity_is_no_truth`.
  - `test_truth_excludes_kotlin_synthetics`: `lambda$x$0`, `access$000`, `-$$ExternalSynthetic…`, `$WhenMappings`, `$default`.
- [ ] **Step 2:** Run `python -m unittest tests.test_bench_mapping -v`. Expected: FAIL (`ModuleNotFoundError`).
- [ ] **Step 3:** Implement `mapping.parse` and `truth.label_pair`.
- [ ] **Step 4:** Run the same command. Expected: PASS.
- [ ] **Step 5:** Commit `bench: R8 mapping parser and ground-truth labels`.

### Task 4: Matcher hardening, a generic match entry point, and the baseline

**Files:**
- Modify: `dexora/migrate.py`
- Create: `dexora/bench/baseline.py`
- Test: `tests/test_bench_matcher.py`

**Interfaces:**
- Produces: `migrate.normalize_type(t: str, keep: frozenset[str]) -> str`.
  - Returns `'L'` for an object type that looks obfuscated and isn't in `keep`; otherwise returns `t` unchanged.
  - "Looks obfuscated" means every package segment and the simple name have length ≤ 2 (for example `La/b;`, `Lx/y/c0;`), or the class is in the default package with a name of length ≤ 2.
  - Arrays keep their `[` prefix.
- Produces: `migrate.normalize_descriptor(desc: str, keep: frozenset[str]) -> str`.
- Produces: `migrate.features(con) -> tuple[list[dict], dict[str, dict]]`, a replacement for `methods(con)` with the same keys plus `norm_desc`, `opcodes: Counter`, `ngrams: Counter` (n = 3), `api_callees: frozenset[str]` (callees under `Landroid/`, `Landroidx/`, `Ljava/`, `Ljavax/`, `Lkotlin/`) and `access`.
  - Call context is computed in a single set-based SQL query.
  - `methods = features` stays as an alias so P5 callers are unchanged.
- Produces: `migrate.match_method(old: dict, new_methods: list[dict], *, keep: frozenset[str] = frozenset()) -> tuple[dict | None, dict]`. Op-free and spec-independent.
  - Hard filter: equal `returns` and equal `norm_desc` parameter list after normalisation.
  - Score: weighted shape similarity (opcode-histogram cosine × 0.5 + 3-gram Jaccard × 0.5), strings Jaccard, call-context Jaccard and API-callee Jaccard.
  - Weights live in `migrate.GENERIC_WEIGHTS`, set on calibration pairs only (Task 8).
  - Accept only a unique best ≥ `MIN_SCORE` with a margin ≥ `MIN_MARGIN`.
- Existing `match_fingerprint(op, old, new_methods)` is unchanged in behaviour (P5 numbers unchanged).
- Produces: `baseline.match(old: dict, new_methods: list[dict], *, keep: frozenset[str] = frozenset()) -> dict | None`.
  - Match when exactly one candidate has equal `returns`, equal normalised parameters, exact `access`, and `old['strings'] ⊆ cand['strings']`.
  - With no strings, the string condition is skipped.
  - The rule is fixed now and never tuned.

- [ ] **Step 1:** Write the failing tests:
  - `test_normalize_obfuscated_types`: `La/b;` → `L`, `Ljava/lang/String;` unchanged, `[La/b;` → `[L`, and a kept class is unchanged.
  - `test_match_method_survives_param_type_rename`: param `La/b;` in v1 becomes `Lc/d;` in v2 and still matches.
  - `test_match_method_rejects_decoy_tie`.
  - `test_match_method_rejects_below_min_score`.
  - `test_baseline_subset_strings_unique`.
  - `test_baseline_ambiguous_rejected`.
  - `test_p5_benchmark_unchanged`: run `migrate.benchmark` on `tests/data/synthetic-decoded{,-v2}` and assert the same summary as `test_migrate`'s existing expectation.
- [ ] **Step 2:** Run `python -m unittest tests.test_bench_matcher -v`. Expected: FAIL.
- [ ] **Step 3:** Implement.
- [ ] **Step 4:** Run `python -m unittest discover -s tests -v`. Expected: all pass.
- [ ] **Step 5:** Commit `migrate: generic obfuscation-aware matcher; bench: Morphe-style baseline`.

### Task 5: Synthetic source set, R8 build wrapper and mutation generator (P7-A)

**Files:**
- Create: `fixture-synth/src/com/dexora/synth/*.java`, 60–100 classes generated once by `scripts/gen-synth.py` from a fixed seed and committed. The set includes:
  - service-like classes with call chains;
  - string-using methods;
  - overloads;
  - look-alike decoy pairs;
  - an entry class `Main` that references everything, so R8 keeps it reachable.
- Create: `fixture-synth/proguard-rules.pro` (`-keep class com.dexora.synth.Main { public static void main(java.lang.String[]); }`, `-dontwarn`, no `-dontoptimize`).
- Create: `dexora/bench/r8.py`, `dexora/bench/mutate.py`, `scripts/gen-synth.py`
- Test: `tests/test_bench_mutate.py`

**Interfaces:**
- Produces: `r8.build(src: Path, out: Path, *, android_jar: Path, d8_jar: Path, rules: Path, min_api: int = 23) -> R8Output(dex_dir: Path, mapping: Path)`.
  - Runs `javac --release 8 -classpath android_jar`, then `java -cp d8_jar com.android.tools.r8.R8 --release --lib android_jar --min-api 23 --pg-conf rules --pg-map-output mapping.txt --output dex_dir`.
- Produces: `r8.baksmali(dex_dir: Path, out: Path, *, jar: Path) -> Path`. Runs `java -jar jar d <dex> -o out/<dexname>` for each `classes*.dex`.
- Produces: `mutate.OPERATORS: tuple[str, ...] = ('rename_method','rename_class','move_method','extract_helper','inline_call','reorder','add_decoy','change_unrelated_string','retype_param_obfuscated','add_param')`.
- Produces: `mutate.generate(src: Path, dst: Path, seed: int, ops: int) -> list[Mutation]`, applied to Java source text.
  - `Mutation(op: str, v1: tuple[str, str, str], v2: tuple[str, str, str] | None, expect: Literal['correct','rejected'])`. The tuples are original dotted class, name and smali descriptor.
  - The expected outcomes are the spec's P7-A list: `add_param` → `rejected`; `add_decoy` → the original must not match the decoy (the original's own truth stays `correct`); every other operator → `correct`.
- Produces: `mutate.truth(mutations, m1: Mapping, m2: Mapping) -> dict[str, Label]`, which maps through both mappings to obfuscated members.

- [ ] **Step 1:** Write the failing tests:
  - `test_each_operator_applies`: every operator changes the source and logs one `Mutation`.
  - `test_generate_deterministic`: same seed gives identical output and log.
  - `test_add_param_expects_rejected`.
  - `test_mutate_truth_maps_through_mapping`: uses the Task 3 mapping fixtures.
- [ ] **Step 2:** Run `python -m unittest tests.test_bench_mutate -v`. Expected: FAIL.
- [ ] **Step 3:** Implement `gen-synth.py` (seed 7), `mutate.py` and `r8.py`. Commit the generated `fixture-synth/`.
- [ ] **Step 4:** Run the tests. Expected: PASS. Locally, check that `javac` compiles `fixture-synth/src` against a stub-free classpath (the sources use only `java.*`).
- [ ] **Step 5:** Commit `bench: synthetic source set, R8 wrapper, mutation generator`.

### Task 6: Sampler, metrics, report and gates

**Files:**
- Create: `dexora/bench/sample.py`, `dexora/bench/report.py`
- Test: `tests/test_bench_report.py`

**Interfaces:**
- Produces: `sample.stratified(labels: dict[str, Label], features_v1: dict[str, dict], *, seed: int, cap: int = 500, deleted_cap: int = 100) -> list[str]`. Deterministic.
  - Strata: has strings or not × obfuscated name or not × body size (`instruction_count` ≤ 10 or > 10) × has obfuscated param types or not.
  - `deleted` cases are added up to `deleted_cap`.
- Produces: `report.evaluate_pair(app: str, v1: str, v2: str, split: Literal['calibration','evaluation'], cases: list[str], labels, v1_feats, v2_feats, keep) -> dict`.
  - Per strategy (`dexora`, `baseline`, `pinned`): counts `correct`, `wrong`, `rejected`, `deleted_rejected`, `changed`, `no_truth`.
  - Derived metrics `precision`, `coverage`, `wrong_rate` and `deleted_rejected_rate`, using the spec's formulas exactly. A metric is `null` when its denominator is 0.
  - Also records runtime and the seed.
- Produces: `report.aggregate(pairs: list[dict]) -> dict` (sums over evaluation pairs only, then the derived metrics).
- Produces: `report.gates(agg: dict, corpus: dict) -> list[str]`. Returns the failing gate names; empty means PASS. Thresholds are exactly the Global Constraints table.
- Produces: `report.SCHEMA_KEYS` and `report.validate(rep: dict) -> None` (raises on a missing or extra key).
- Produces: `report.render_markdown(rep: dict) -> str`.

- [ ] **Step 1:** Write the failing tests:
  - `test_metrics_formulas`: hand-built counts give exact precision, coverage, wrong_rate and deleted_rejected_rate values.
  - `test_metrics_empty_strata_are_null`.
  - `test_gates_each_threshold`: one failing input per gate, plus an all-pass input.
  - `test_aggregate_ignores_calibration`.
  - `test_sample_deterministic_and_capped`.
  - `test_report_validate_rejects_extra_key`.
- [ ] **Step 2:** Run `python -m unittest tests.test_bench_report -v`. Expected: FAIL.
- [ ] **Step 3:** Implement.
- [ ] **Step 4:** Run the tests. Expected: PASS.
- [ ] **Step 5:** Commit `bench: sampler, metrics, report schema, hard gates`.

### Task 7: The `synthetic` CI job and P7-A gate

**Files:**
- Create: `dexora/bench/run.py` (CLI `python -m dexora.bench.run synthetic|corpus-build|evaluate|compare …`)
- Create: `.github/workflows/bench.yml`, job `synthetic`
- Modify: `.github/workflows/unit.yml` (add `fixture-synth/` to the unit path gate)
- Create: `docs/P7-BENCHMARK.md` (method; P7-A results section)

**Interfaces:**
- Produces: `run.synthetic(*, sdk: Path, baksmali_jar: Path, out: Path, seed: int = 7, variants: int = 24) -> dict`.
  - Builds v0 with R8, then 24 variants (each with 3 mutations from a seed-derived sequence that covers every operator).
  - Runs baksmali, then `build_dex`, then `features`, then `match_method` and `baseline.match` for each mutation case.
  - Asserts the synthetic gate: 0 `wrong`, and every operator present.
  - Writes `out/synthetic-report.json`.
- The baksmali download is pinned: version `3.0.9`, plus the SHA-256 recorded in `bench/tools.json`. The value is computed once from Maven Central and cross-checked against Central's published `.sha1`. A mismatch fails closed.
- Job `synthetic`:
  - Triggers: `push` and `workflow_dispatch`, with a path gate on `dexora/bench/**`, `dexora/migrate.py`, `dexora/index.py`, `fixture-synth/**`, `bench/**` and `scripts/gen-synth.py`.
  - Reuses the SDK setup steps from `android.yml` (build-tools 35.0.0, platform 35).
  - Uploads `synthetic-report.json` only.

- [ ] **Step 1:** Write the failing test `test_run_synthetic_wiring` with a fake `r8`/`baksmali` that copy the pre-made smali trees in `tests/data/dex-smali/`. Assert that the report has all keys and that the gate is evaluated.
- [ ] **Step 2:** Run it. Expected: FAIL.
- [ ] **Step 3:** Implement `run.synthetic` and the workflow job.
- [ ] **Step 4:** Push. Expected: `synthetic` passes in CI, with 0 wrong and all operators covered. Read the downloaded report, not just the job status. If the gate fails, fix the matcher's root cause. Never adjust an expectation to pass.
- [ ] **Step 5:** Record the P7-A results in `docs/P7-BENCHMARK.md`. Commit. Open the P7-A draft PR, run full CI and merge on a guarded head.

### Task 8: Corpus selection, source-tree truth input and the `build-corpus` job (P7-B)

**Files:**
- Create: `bench/corpus.json` (`apps: [{id, repo, licence, module, tags: [{tag, sha}], jdk, wrapper_sha256}]`)
- Create: `dexora/bench/corpus.py`, `dexora/bench/source.py`
- Test: `tests/test_bench_corpus.py`
- Modify: `.github/workflows/bench.yml` (add job `build-corpus`)

**Interfaces:**
- Produces: `corpus.check_app(repo_dir: Path, module: str) -> list[str]`. Returns the failed selection rules: licence not in the allowed set; no `minifyEnabled true` / `isMinifyEnabled = true` in the release build type of `module/build.gradle(.kts)`; non-JVM framework markers (`flutter`, `react-native`); missing `gradlew`.
- Produces: `corpus.load(path) -> dict`, which validates the shape and that the selection floor of ≥ 5 apps × ≥ 3 tags is met.
- Produces: `source.methods(src_root: Path) -> set[tuple[str, str]]`. Holds (original dotted class, method name) pairs from `.java` and `.kt` files, using a declaration regex for Java methods and Kotlin `fun`. Nested classes are joined with `$`. This deliberately over-approximates presence, which makes `deleted` stricter.
- Job `build-corpus`:
  - Trigger `workflow_dispatch` only. `permissions: {}`. Matrix over app × tag from `corpus.json`.
  - Steps: `actions/checkout` of the app repo at the pinned SHA (into `app/`, without persisting credentials). Verify the wrapper SHA-256. Run `./gradlew :<module>:assembleRelease -x lint` with the signing config overridden by an init script that removes `signingConfig`, so the build is unsigned.
  - Copies only `classes*.dex` and `mapping.txt`, plus `source-methods.json` from `source.methods`.
  - Records `sha256` of each DEX in `manifest.json`, then saves to `actions/cache` under key `bench-corpus-<app>-<sha>-jdk<jdk>-v1`.
  - A build failure fails the matrix cell. It is visible, and the tag is replaced in `corpus.json` by the next tag in a follow-up commit, never silently.
- Candidate choice is done in this task by cloning each candidate from the spec's pool, running `corpus.check_app` and doing a trial `assembleRelease` in CI. The first 5 that pass are recorded, each with 3 consecutive release tags; the first pair is labelled calibration and the rest evaluation.

- [ ] **Step 1:** Write the failing tests:
  - `test_check_app_rules`: fixture build files for minify on/off, Flutter and licence.
  - `test_corpus_load_floor`: 4 apps raises.
  - `test_source_methods_java_kotlin_nested`.
- [ ] **Step 2:** Run them. Expected: FAIL.
- [ ] **Step 3:** Implement. Dispatch the `build-corpus` trial and fill `corpus.json` from the results.
- [ ] **Step 4:** Run the tests. Expected: PASS. The dispatch shows every matrix cell green, and the cache entries exist (`gh api repos/ramanacr/dexora/actions/caches`).
- [ ] **Step 5:** Commit `bench: corpus selection and isolated corpus builds`.

### Task 9: Calibration, then `evaluate` ×2 and `compare` under hard gates

**Files:**
- Modify: `dexora/bench/run.py` (`evaluate`, `compare`)
- Modify: `.github/workflows/bench.yml` (jobs `evaluate` with matrix `repeat: [1, 2]`, and `compare`)
- Modify: `dexora/migrate.py` (`GENERIC_WEIGHTS`, set from calibration)
- Modify: `docs/P7-BENCHMARK.md`, `CLAUDE.md`

**Interfaces:**
- Produces: `run.evaluate(corpus: dict, cache_dir: Path, baksmali_jar: Path, out: Path, *, split: Literal['calibration','evaluation','all'] = 'all') -> dict`.
  - Restores each DEX and checks its SHA-256 against `manifest.json`; a mismatch fails closed.
  - Then runs baksmali → `build_dex` (with limits `max_files=200000`, `max_file_bytes=64 MiB`) → features → labels → sample (seed = 1729) → `report.evaluate_pair`.
  - Writes `bench-report.json` and `bench-report.md`.
- Produces: `run.compare(a: Path, b: Path) -> None`. Requires byte-identical reports after removing the `runtime_seconds` fields, and then requires `report.gates(...) == []`.
- `evaluate` job: `permissions: contents: read`, restores the caches read-only, uploads reports only.

- [ ] **Step 1:** Write the failing tests:
  - `test_compare_ignores_runtime_only`.
  - `test_compare_fails_on_gate`.
  - `test_evaluate_rejects_tampered_dex`: the manifest hash differs.
- [ ] **Step 2:** Run them. Expected: FAIL.
- [ ] **Step 3:** Implement. Dispatch with `split=calibration`, tune `GENERIC_WEIGHTS` on the calibration pairs only, and record the chosen weights and calibration numbers in `docs/P7-BENCHMARK.md`. Commit the weights **before** any evaluation run.
- [ ] **Step 4:** Dispatch the full run: build-corpus (cached), evaluate ×2, compare. The gates decide.
  - **PASS:** record the results.
  - **FAIL:** record the results and the failing gates as P7-B NO-GO in `docs/P7-BENCHMARK.md` and `CLAUDE.md`, and report to the owner. Do not retune on evaluation pairs, and do not relax a threshold.
- [ ] **Step 5:** Commit. Open the P7-B draft PR, run full CI and merge on a guarded head. The PR merges either way, because recording a NO-GO is a valid outcome; the gate result is stated in the PR title.

### Task 10: P7-C — live planner cost (dispatch-only, owner-gated)

**Files:**
- Create: `dexora/bench/planner_cost.py`
- Create: `bench/planner-requests.json` (10 natural-language requests against the fixture)
- Test: `tests/test_bench_planner_cost.py`
- Modify: `.github/workflows/bench.yml` (job `planner-cost`: `workflow_dispatch` input `confirm_spend`; `permissions: contents: read`; `env: ANTHROPIC_API_KEY: ${{ secrets.ANTHROPIC_API_KEY }}`; skipped with a notice if the secret is empty)

**Interfaces:**
- Consumes: `plan.ClaudeProvider` and `plan.create_plan` from P3, unchanged.
- Produces: `planner_cost.run(requests: list[str], provider, index_db: Path, decoded: Path, *, max_usd: float) -> dict`.
  - Per request: `input_tokens`, `output_tokens`, `cost_usd` (Opus 5.5 at $4 per MTok input and $20 per MTok output) and plan validity.
  - `context_ratio` = indexed context bytes ÷ whole decoded-tree text bytes.
  - Stops before a request if the running cost would exceed `max_usd`.

- [ ] **Step 1:** Write the failing tests with a fake client that returns `usage`:
  - `test_cost_accounting`.
  - `test_stops_at_spend_cap`.
  - `test_context_ratio_below_one`.
- [ ] **Step 2:** Run them. Expected: FAIL.
- [ ] **Step 3:** Implement.
- [ ] **Step 4:** Run the tests. Expected: PASS. The live run happens only after the owner adds `ANTHROPIC_API_KEY`, sets `max_usd` and dispatches. Until then, record P7-C as "implemented, not run" in `docs/P7-BENCHMARK.md`.
- [ ] **Step 5:** Commit. Open a PR, run full CI and merge on a guarded head.
