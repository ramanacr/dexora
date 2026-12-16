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
