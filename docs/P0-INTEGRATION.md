# P0 integration evidence
Status: fixture execution passed; per-binary native audit complete (17 December 2026); owner GO for P0-D recorded (gates binding); full CI green at 5c61c96. Two independent Ubuntu hosted runners use fresh API 35 AVDs and disposable signing keys; the final job compares canonical decoded manifest/resource/Smali digests and tool provenance. APKs and keys are not uploaded. Unit tests are mandatory. Android SDK packages include moving revisions (emulator, system image and platform-tools); record sdkmanager inventory. Reproducibility is scoped to decoded content, not APK bytes or full behavioral equivalence.

Font verification: the fixture exposes actual TextView.getTextSize() pixels via accessibility; the external verifier independently calculates expected pixels using adb display density and fixed font scale 1.0. This is fixture readback, not generic visual font measurement. Original, unchanged control and patched screenshots/XML are retained.

Dependency inventory (preliminary, not full legal audit):
- Apktool 2.12.1, Apache-2.0 upstream: https://github.com/iBotPeaches/Apktool/tree/v2.12.1 ; publisher checksum https://apktool.org/blog/apktool-2.12.1/ ; pin chosen for 2.x compatibility, not latest. Audit bundled libraries and known vulnerabilities before production.
- Android SDK platform 35, build-tools 35.0.0, platform-tools, emulator and system image: Android SDK terms https://developer.android.com/studio/terms ; not redistributed. Exact package revisions recorded by CI.
- Runner-provided OpenJDK 17 and Python 3: versions recorded; review distribution notices and licenses. No third-party Python dependencies.
- All workflow action references are pinned to commits resolved from the successful run (including download-artifact, checkout and setup-python). The updated workflow must pass again.
- GitHub hosted runner image and SDK packages may change; do not claim fully hermetic build.

P0 GO/NO-GO requires completed CI, evidence review and full dependency audit plus owner approval. No arbitrary third-party APKs in scope.

CI attempt 49615734021: both unit checks passed; SDK installation failed because sdkmanager was absent from PATH. No APK stage executed. Corrected discovery to use the SDK's command-line tools directory and checksum-verified official Google fallback (15859902; https://developer.android.com/studio#command-line-tools-only). Retry required.

Attempt 49615968953: SDK setup and verified Apktool download passed on both jobs. One KVM check failed; other passed KVM but runtime script exited 127 before APK build. Exact missing executable/library is not yet confirmed because stderr was redirected into artifacts. Split static APK validation into independent jobs ahead of emulator checks; added host libraries, explicit KVM diagnostics and console logs. Both static and runtime repeat comparisons are still mandatory.

Attempt 49617495029: both static APK reconstruction/signing jobs and static semantic comparison passed. Both runtime jobs failed before APK installation because emulator could not locate dexora-ci.ini. Explicit shared AVD/user home, discovery assertions and early emulator process checks added. Runtime and full dependency audit remain pending.

## Successful run and independent evidence review

Run 49623600570 at f4319f1dd08eef9042a58731a4fa7dfdf441f948: all six Android jobs passed; run 49623600584: four unit jobs passed (33 tests per matrix job). All four ZIP artifact SHA-256 values were independently compared with the GitHub artifact metadata. Both runtime reports and all six UI XML dumps were reviewed; original and unchanged control: 14 px and MODE: DEFAULT; patched: 24 px and MODE: LARGE. Branding changed only as intended, unchanged marker retained. Original and control screenshots from runtime repeat 1 are byte-identical; patched screenshot visibly differs. Both repeat pairs agreed on decoded semantic fingerprints (control 99b28f7a701e33c502e42a9313376e83386401512d94d45fa2b3e1d8e7356a02; patched 4ae802977e1a400afe58b228f8b2441e1e87e8a26b14a69adac52ab9791b9d48). APK hashes differ, as expected with independent ephemeral signing keys. The logs and report validate the fixture only, not arbitrary APKs.

Audit extension: the verified Apktool release JAR is inspected without executing or redistributing it. An independent Maven runtime graph of the published CLI module produces a CycloneDX SBOM, dependency tree and OSV query results; archive inventory records paths/hashes, class namespaces, notice paths and embedded binary paths. Maven metadata does not prove the exact shaded/optimized JAR dependency closure. Review the archive and graph, identify exact embedded components/versions/licenses, account for unknowns, and assess each advisory before closing #4 or merging. OSV results are time-dependent and not a proof of security. No SDK, JAR, APK, or key is uploaded. CI job success alone is not the audit acceptance gate.

Upstream resources: https://github.com/iBotPeaches/Apktool/blob/v2.12.1/gradle/libs.versions.toml ; https://github.com/iBotPeaches/Apktool/blob/v2.12.1/brut.apktool/apktool-cli/build.gradle.kts ; https://apktool.org/blog/apktool-2.12.1/ ; https://github.com/iBotPeaches/Apktool/security/advisories .

## Dependency evidence review, 16 December 2026

Run 49700324731, artifact 16954272542: independent ZIP SHA-256 validation (b6009f706598025473af26e7e339f2b87d6a6271f82c0ce00ffe8c7de75531bc). Published Maven graph includes 29 components, while the actual R8-shrunk Apktool 2.12.1 archive has 1,254 entries. The graph is an upper-bound inventory, not evidence that every component is executed or present in the binary.

- Apktool CLI/lib and five brut.j modules 2.12.1: Apache-2.0. Upstream release source: https://github.com/iBotPeaches/Apktool/tree/v2.12.1
- Commons CLI 1.10.0, IO 2.20.0, Lang3 3.18.0, Text 1.14.0: Apache-2.0.
- Smali, baksmali, dexlib2 and smali-util 3.0.9: BOM omits license fields. Upstream tag's license identifies BSD-3-Clause for project code and Apache-2.0 for included AOSP/Guava portions: https://github.com/google/smali/blob/3.0.9/LICENSE
- Guava 33.4.8-jre, failureaccess 1.0.3, listenablefuture 9999.0-empty-to-avoid-conflict-with-guava, jsr305 3.0.2, jspecify 1.0.0, error_prone_annotations 2.36.0, j2objc-annotations 3.0.0, JCommander 1.64: Apache-2.0 per published POM metadata.
- ANTLR and ANTLR runtime 3.5.2, ST4 4.0.8, StringTemplate 3.2.1 and ANTLR2 2.7.7: BSD-family (ANTLR2 BSD-3-Clause per BOM; reconcile exact notices of others).
- XML Pull 1.1.3.1: Public Domain per published POM; source license URL http://www.xmlpull.org/v1/download/unpacked/LICENSE.txt .
- One OSV advisory: Guava GHSA-xxph-c9ww-hj94/CVE-2026-102554 (https://github.com/advisories/GHSA-xxph-c9ww-hj94); affected Java deserialization classes are absent by name from the pinned, shrunk release inventory. P0 generates fixture content, does not consume arbitrary files, and will reject an unverified Apktool JAR even when invoked outside CI. Do not interpret this as a clean bill of health for general use. Recheck patched upstream version/dependency and isolated untrusted-input handling before production. Latest upstream 3.0.3 also declares an affected Guava version, so switching majors is not itself a fix.
- All 11 prebuilt asset paths and sizes match the upstream v2.12.1 tag; the new audit additionally requires exact Git blob IDs to match, records the embedded POM properties/notice texts and records the evidence without distributing binaries. AAPT2 is from upstream Android 16 refresh commit 13404994836c2d40e4426954e5d8f066465ead59; framework is from API 36 support commit e2bcde73f918a7f11380880e328095085b6d3f7c. AAPT1 legacy binaries have separately documented source history; actual runtime uses AAPT2. AOSP source is primarily Apache-2.0; native transitive notices need review before any binary redistribution.
- Android tools recorded in successful run: API35 platform rev2, build-tools 35.0.0, emulator 37.3.10, platform-tools 37.0.3, API35 default x86_64 image rev2; Temurin 17.0.21.1+2. SDK under Android SDK terms, not redistributed: https://developer.android.com/studio/terms . JDK and SDK distribution-specific third-party notices govern those tools; no redistribution or production claim.

Review the enhanced audit artifact on the new head. Reconcile exact Maven/embedded POM versions and notices, check the prebuilt source-match report, document residual native metadata limits, verify all CI, and do not merge until final review is complete.

## Native AAPT/AAPT2 build-graph and licensing review, 16 December 2026

### Evidence found

- Apktool v2.12.1 commit [13404994836c2d40e4426954e5d8f066465ead59](https://github.com/iBotPeaches/Apktool/commit/13404994836c2d40e4426954e5d8f066465ead59) updates the five packaged AAPT2 platform binaries and identifies the change as an upgrade to AOSP Android 16 sources. This establishes the upstream Apktool source-change reference and exact packaged file identity already checked by the audit. It does not provide a reproducible binary build record, compiler/linker versions, or a signed build attestation.
- The AOSP Android 16 frameworks/base/tools/aapt2/Android.bp host build recipe declares static dependencies on libandroidfw, libutils, liblog, libcutils, libexpat, libziparchive, libpng, libbase, libprotobuf-cpp-full, libz, libbuildversion, and libidmap2_policies, plus libc++_static. The recipe explicitly says not to add shared libraries for host AAPT2. Source: [AOSP AAPT2 Android.bp](https://android.googlesource.com/platform/frameworks/base/%2B/android16-release/tools/aapt2/Android.bp) and [indexed build recipe excerpt](https://android.googlesource.com/platform/frameworks/base/%2B/4c8378aa628f3c4b4101f9b1b1abf6ec38c32f5e/tools/aapt2/Android.bp).
- The AOSP AAPT1 host recipe declares static dependencies including libandroidfw, libpng, libutils, liblog, libcutils, libexpat, libziparchive, libbase, libz, and libandroidfw_pathutils. Source: [AOSP AAPT Android.bp](https://android.googlesource.com/platform/frameworks/base/%2B/android16-release/tools/aapt/Android.bp). AAPT1 binaries are present in the Apktool archive, but the P0 workflow's intended decode/rebuild path uses the current AAPT2 tooling; presence in the archive is not proof of use in this fixture run.
- AOSP's Expat package metadata explicitly flags **special licensing conditions** and says to consult package owners and opensource-licensing@google.com before depending on it. Its declared license kinds include CC0-1.0, MIT, GFDL by exception, and legacy notices/unencumbered terms; its license text is COPYING. Source: [AOSP Expat Android.bp, Android 16.0.0_r3](https://android.googlesource.com/platform/external/expat/%2B/refs/tags/android-16.0.0_r3/Android.bp). This is a concrete item requiring legal/licensing disposition; do not flatten it to a generic Apache-2.0 AOSP label.
- AOSP's libpng package metadata declares a mixed set of license kinds (Apache-2.0, BSD, CC0-1.0, MIT, W3C, Zlib and legacy terms) and points to its LICENSE file. Source: [AOSP libpng Android.bp](https://android.googlesource.com/platform/external/libpng/%2B/refs/tags/android-security-16.0.0_r7/Android.bp). This further shows why an AOSP top-level license label is not a complete per-component notice inventory.
- The upstream AAPT1/AAPT2 build recipes are build-graph evidence, not proof of the exact transitive objects linked into the specific prebuilt executables. The Apktool commit updates binaries but does not publish a per-binary SBOM, complete static-link manifest, reproducible build logs, or toolchain attestation.

### Scope and disposition

- Dexora's current P0 workflow downloads the pinned Apktool 2.12.1 JAR into the CI runner's temporary directory, verifies its SHA-256, and uses it as a build/decode tool. The JAR and its embedded prebuilt AAPT/framework assets are not committed to this repository or uploaded as CI artifacts. The repository also uses separately installed Android SDK build tools. Therefore the current repository does not redistribute those third-party binaries. This is a scope fact, not a legal conclusion that no obligations apply to use or future distribution.
- The 11/11 CI result and exact upstream Git blob matches establish integrity and source-file identity. They do **not** establish complete binary provenance or static-link closure. The AOSP recipes provide a declared dependency list, but exact versions and notices for every transitive native component in the distributed prebuilt AAPT executables remain unverified.
- Expat's explicit special-licensing warning must be referred for a licensing/legal determination before treating the native tool dependency audit as fully cleared. Do not claim that a source build recipe alone resolves that condition.
- Before any future product/package redistribution of Apktool, AAPT/AAPT2, framework JARs, or SDK/JDK tools, perform a separate distribution-specific review: obtain exact binary SBOM/build provenance, resolve all transitive component versions and notices, preserve required notices/source offers, and obtain legal review for Expat and any mixed-license components.

### P0-D status (superseded by the 17 December 2026 per-binary review below)

**Not yet closed.** Technical fixture and reproducibility checks pass on the current PR head (11/11 jobs). The native source build recipes and important license metadata are now better documented, but exact static-link component/version/notice closure and the Expat licensing disposition remain unresolved. Keep issue #4 open and PR #1 draft; do not merge or start P1 until this gate has a defensible final disposition.

## Per-binary native fingerprint and Expat licensing review, 17 December 2026

Method: the pinned Apktool 2.12.1 JAR (SHA-256 66cf4524…aeafa, re-verified) was downloaded to scratch storage outside the repository; the 11 `prebuilt/` members were inspected with `file`, `readelf`, `llvm-objdump`/`objdump` and byte-string search only. Nothing was executed or committed. The CI audit now repeats this without extraction or execution (`native_fingerprints()` in `scripts/apktool-audit.py`, output `native-fingerprints.json`) and fails closed if any expected marker drifts or an asset is missing. Markers are self-reported version strings compiled into the libraries; they are strong evidence of which component release was linked, not a linker map.

### Which assets P0 actually executes

- Apktool selects `/prebuilt/<os>/aapt[2][_64][.exe]` by OS and JVM bitness and uses aapt2 by default (`AaptManager.getAaptBinary`, `OSDetection.is64Bit`, v2.12.1 source). On the hosted Ubuntu x86-64 runner with a 64-bit JVM, `apktool b` runs **`prebuilt/linux/aapt2_64`**. `apktool d` does not invoke aapt.
- `prebuilt/android-framework.jar` is read as data (it contains only `AndroidManifest.xml` and `resources.arsc`; no code, no notice file).
- The other nine binaries are present in the JAR but are not executed by P0. The initial fixture build uses the separately installed SDK build-tools 35.0.0 `aapt2` (Android SDK terms; not part of this table).

### Per-asset evidence

| Asset | SHA-256 | Format / linkage | Expat | libpng | zlib | Toolchain / runtime markers | P0 use |
|---|---|---|---|---|---|---|---|
| linux/aapt2_64 | a5ee6003d22529fa94f3da3b791e9a3ead30c2aca66994938e81d2c93f05c8fd | ELF x86-64, fully static | 2.6.4 | 1.6.44 | 1.3.0.1 | Android clang/LLD 20.0.0 (r547379); static glibc from Ubuntu eglibc sysroot (GCC 4.7.3 Ubuntu/Linaro, GCC 4.8.3 crt); libc++abi/libunwind; protobuf | **Executed by `apktool b`** |
| linux/aapt2 | faf32ecb2f7a460d327bce1e979ea74c95ac2a7776f3736b4bd9fc8a0fb6e51d | ELF i386, fully static | 2.6.4 | 1.6.44 | 1.3.0.1 | same as above | Not executed |
| linux/aapt_64 | e5df8d2bfbccef9664f3cb4ec808e6bb51c4cc1af4e9b28050a9bf29ae6d61b0 | ELF x86-64, fully static | 2.5.0 | 1.6.39 | 1.2.13 | Android clang/LLD 17.0.2 (r487747c); static Ubuntu eglibc | Not executed |
| linux/aapt | 8d6406e72502fd616ee235ebe2ae11b77c6906613b4e6c8a8dc44e42c3715ec6 | ELF i386, fully static | 2.5.0 | 1.6.39 | 1.2.13 | same as aapt_64 | Not executed |
| macosx/aapt2_64 | 5da28e9fb72bfd3452c56f21ddd084787e1833cdf27e99b7588bbd4aba6585ca | Mach-O universal x86-64+arm64; only `libSystem.B.dylib` | 2.6.4 | 1.6.44 | 1.3.0.1 | — | Not executed |
| macosx/aapt_64 | 63a8cade4592228846abb89b64ade8af29ab8b8626b5ec8ae068b8128f199b4f | Mach-O universal; only `libSystem.B.dylib` | 2.5.0 | 1.6.39 | 1.2.13 | — | Not executed |
| windows/aapt2_64.exe | b39c3ec3f8cba2ce36749546802a60141f879c950b308a92c759daf5cab2c843 | PE32+ x86-64; imports Windows system/UCRT DLLs only | 2.6.4 | 1.6.44 | 1.3.0.1 | mingw-w64 v6.x runtime + winpthreads, GCC 4.8.3 runtime | Not executed |
| windows/aapt2.exe | 12cd2ec10cd568b179d7d0f713455f2f5438e66dbd9d8fa119e833d5208460b4 | PE32+ **x86-64** despite the 32-bit name | 2.6.4 | 1.6.44 | 1.3.0.1 | same as above | Not executed |
| windows/aapt_64.exe | 768dfea5d31f6b4c7c4d4d119fe8e1398d7fd3dfa96c49fca89be7db09352e68 | PE32+ x86-64 | 2.5.0 | 1.6.39 | 1.2.13 | mingw-w64 runtime | Not executed |
| windows/aapt.exe | 8ad3b32443cc34d33e9227df12ad2ff6ea21fac76fedc7119df447d31c130b4a | PE32 i386 | 2.5.0 | 1.6.39 | 1.2.13 | mingw-w64 v6.x runtime | Not executed |
| android-framework.jar | 1ef3b7ae9e0dd44d01958e798a75593e8ed1a948e309932b30a691312867249f | ZIP with manifest + resources.arsc | n/a | n/a | n/a | AOSP framework-res data (API 36 commit e2bcde7) | Read as resource data |

### Provenance findings

- **Source fork, not pristine AOSP.** Apktool's `INTERNAL.md` (v2.12.1) states the binaries are built from the modified fork https://github.com/iBotPeaches/platform_frameworks_base with Apktool-specific relaxations, then stripped, with libc++ forced static. Its listed source tags (aapt2 `android-14.0.0_r54`, aapt1 `android-14.0.0_r2`) are stale for aapt2: the binaries embed clang 20 and the update commit 1340499 says Android 16.
- **AAPT2 corresponding-source commit not located.** Public fork branches are `main` (2023-07), `apktool_14.0.0` (2023-10) and `apktool-3.0.x`/`3.0.2`/`3.1` (Sep 2025 onwards). None was found that corresponds to the July 2025 aapt2 binaries in 2.12.1. The binaries also do not match the `android-16.0.0_r3` third-party versions (AOSP Expat METADATA there is R_2_7_1 and zlib.h is 1.3.1, versus embedded 2.6.4 and 1.3.0.1), confirming they came from an earlier, unidentified AOSP snapshot. Exact binary-to-source mapping is therefore **unknown**; only the embedded component release versions are verified.
- **AAPT1** binaries (clang 17.0.2) are consistent with the documented `android-14.0.0_r2` + `apktool_14.0.0` fork era; not independently reproduced.
- AOSP's zlib is the Chromium fork (`external/zlib` METADATA); the embedded `1.3.0.1` is that fork's version string, not an upstream madler tag.
- No reproducible-build record, linker map, SBOM or toolchain attestation is published upstream for any of these binaries.

### Licensing disposition (engineering assessment, not legal advice)

- **Expat — resolved for P0 use.** AOSP's warning (`external/expat` Android.bp/METADATA at android-16.0.0_r3: `license_type: BY_EXCEPTION_ONLY`, `license_note: "contains GFDL documentation"`) arises from GFDL-licensed documentation. In upstream libexpat R_2_6_4 the only GFDL file is `expat/doc/xmlwf.xml`; the three files AOSP compiles into `libexpat` (`xmlparse.c`, `xmlrole.c`, `xmltok.c`) each state "Licensed under the MIT license", and `COPYING` is MIT. The GFDL documentation is not compiled into the AAPT binaries. Conclusion: the Expat code in these binaries is MIT; its only obligation is to retain the copyright/permission notice when redistributing. P0 does not redistribute, so P0 incurs no Expat obligation. Confirm with counsel/opensource-licensing before any future redistribution.
- **Statically linked glibc (Linux binaries) — redistribution-only question.** The Linux binaries embed Ubuntu eglibc (LGPL-2.1-or-later) statically. LGPL static linking can require relinkable object files or equivalent when *distributing* the combined executable. That obligation sits with distributors (Apktool upstream today). P0 only downloads and runs the tool, so it is not triggered; it must be resolved before Dexora ships or mirrors these binaries.
- **Other declared components** (upstream licences, for future NOTICE work; not verified per object): libpng (libpng-2.0/PNG Reference Library licence), Chromium zlib (Zlib), protobuf (BSD-3-Clause), LLVM libc++/libc++abi/libunwind/compiler-rt (Apache-2.0 WITH LLVM-exception), GCC runtime objects (GPL-3.0 WITH GCC-exception-3.1), mingw-w64 runtime/winpthreads (ZPL-2.1/MIT-style mix), AOSP libraries and framework resources (Apache-2.0), Apktool fork patches (Apache-2.0).

### Security applicability of embedded native versions

OSV commit queries on 17 December 2026 (time-dependent; may over-include): Expat R_2_6_4 → 40 records (e.g. CVE-2024-8176, CVE-2025-59375); Expat R_2_5_0 → 46; libpng v1.6.44 → 13 (e.g. CVE-2025-64505, CVE-2025-65018); libpng v1.6.39 → 11; madler zlib v1.2.13 → 5 (CVE-2023-45853 is minizip, not linked by AAPT); Chromium zlib 1.3.0.1 has no upstream tag to query. P0 runs `aapt2_64` only on the project-owned, generated fixture, so these parser flaws have no untrusted-input path in P0 scope. This is a **hard gate for P1+**: Dexora must not run these prebuilt AAPT binaries on untrusted/third-party APKs without a sandbox and current, provenance-verified builds.

### Proposed P0-D disposition

Every item is now classified: verified (asset identity, executed asset, embedded component versions, Expat code licence, non-redistribution), unknown-but-bounded (exact AAPT2 source commit and full static-link closure; not obtainable from public upstream evidence), and deferred to a redistribution/production gate (glibc LGPL relinking, full NOTICE bundle, native advisories, legal review). Recommendation: **GO for P0 closure** on the basis that P0 is a CI-only, non-redistributing, trusted-fixture reference, with the deferred items recorded as binding gates before any redistribution, production use or untrusted input. Accepting these residual unknowns is an owner risk decision.

**Owner decision, 17 December 2026: GO for P0-D, gates binding.** The four deferred items (static glibc LGPL relinking, full NOTICE bundle, legal review, native advisories) are binding gates before any redistribution, production use or untrusted input. Full CI then passed at `5c61c96` (unit run 50022498786; Android run 50022498787, attempt 2 after a Maven Central HTTP 429 in attempt 1). Evidence artifact 17099929346 (SHA-256 70d07904…721c, independently matched): native fingerprints MATCH for all 10 AAPT binaries, prebuilt source match MATCH, OSV results unchanged. P1 requires a separate owner GO.

## CI docs-only commit gate correction, 16 December 2026

The first path-filter approach did not meet the per-commit requirement while a PR was open: GitHub evaluates pull_request path filters against the three-dot diff for the whole PR, so a docs-only commit can still match code files already present in that PR. This behavior was observed on PR #1; documentation-only commits started full CI runs.

The workflows now use a lightweight changed-files job instead:

- On push, compare the event's before SHA with the pushed head SHA. This covers all commits in that push and works for feature branches as well as main.
- On pull_request opened/reopened/ready_for_review, compare the PR base SHA with the PR head SHA so a newly opened code PR receives full checks.
- Do not trigger on pull_request synchronize. Subsequent branch updates arrive as push events, where the changed-files job can distinguish the latest push from earlier PR changes.
- The unit workflow treats dexora/, fixture/, tests/, scripts/ and its own workflow file as relevant. The Android workflow uses the same paths and its own workflow file.
- For docs-only pushes, the lightweight changes job still runs and succeeds; the expensive unit matrix and Android build/emulator jobs are skipped. A skipped job is preferable to a workflow omitted by a path filter when branch protection may require a check result.
- workflow_dispatch remains an explicit full run.

This intentionally means a small workflow run still occurs for a docs-only push; the expensive test/build jobs do not. Verify the current-head workflow runs after these workflow edits, then verify a docs-only checkpoint produces only successful changes-gate jobs and skipped heavy jobs. Do not claim the behavior is proven until those run results are inspected.
