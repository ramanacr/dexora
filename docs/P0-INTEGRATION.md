# P0 integration evidence
Status: fixture execution passed; final dependency review and merge pending. Two independent Ubuntu hosted runners use fresh API 35 AVDs and disposable signing keys; the final job compares canonical decoded manifest/resource/Smali digests and tool provenance. APKs and keys are not uploaded. Unit tests are mandatory. Android SDK packages include moving revisions (emulator, system image and platform-tools); record sdkmanager inventory. Reproducibility is scoped to decoded content, not APK bytes or full behavioral equivalence.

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

### P0-D status

**Not yet closed.** Technical fixture and reproducibility checks pass on the current PR head (11/11 jobs). The native source build recipes and important license metadata are now better documented, but exact static-link component/version/notice closure and the Expat licensing disposition remain unresolved. Keep issue #4 open and PR #1 draft; do not merge or start P1 until this gate has a defensible final disposition.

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
