# P0 integration evidence
Status: pending CI execution. Two independent Ubuntu hosted runners use fresh API 35 AVDs and disposable signing keys; the final job compares canonical decoded manifest/resource/Smali digests and tool provenance. APKs and keys are not uploaded. Unit tests are mandatory. Android SDK packages include moving revisions (emulator, system image and platform-tools); record sdkmanager inventory. Reproducibility is scoped to decoded content, not APK bytes or full behavioral equivalence.

Font verification: the fixture exposes actual TextView.getTextSize() pixels via accessibility; the external verifier independently calculates expected pixels using adb display density and fixed font scale 1.0. This is fixture readback, not generic visual font measurement. Original, unchanged control and patched screenshots/XML are retained.

Dependency inventory (preliminary, not full legal audit):
- Apktool 2.12.1, Apache-2.0 upstream: https://github.com/iBotPeaches/Apktool/tree/v2.12.1 ; publisher checksum https://apktool.org/blog/apktool-2.12.1/ ; pin chosen for 2.x compatibility, not latest. Audit bundled libraries and known vulnerabilities before production.
- Android SDK platform 35, build-tools 35.0.0, platform-tools, emulator and system image: Android SDK terms https://developer.android.com/studio/terms ; not redistributed. Exact package revisions recorded by CI.
- Runner-provided OpenJDK 17 and Python 3: versions recorded; review distribution notices and licenses. No third-party Python dependencies.
- GitHub Actions checkout and upload-artifact pinned to commit; download-artifact v4 tag remains mutable and must be pinned after review.
- GitHub hosted runner image and SDK packages may change; do not claim fully hermetic build.

P0 GO/NO-GO requires completed CI, evidence review and full dependency audit plus owner approval. No arbitrary third-party APKs in scope.

CI attempt 49615734021: both unit checks passed; SDK installation failed because sdkmanager was absent from PATH. No APK stage executed. Corrected discovery to use the SDK's command-line tools directory and checksum-verified official Google fallback (15859902; https://developer.android.com/studio#command-line-tools-only). Retry required.

Attempt 49615968953: SDK setup and verified Apktool download passed on both jobs. One KVM check failed; other passed KVM but runtime script exited 127 before APK build. Exact missing executable/library is not yet confirmed because stderr was redirected into artifacts. Split static APK validation into independent jobs ahead of emulator checks; added host libraries, explicit KVM diagnostics and console logs. Both static and runtime repeat comparisons are still mandatory.

Attempt 49617495029: both static APK reconstruction/signing jobs and static semantic comparison passed. Both runtime jobs failed before APK installation because emulator could not locate dexora-ci.ini. Explicit shared AVD/user home, discovery assertions and early emulator process checks added. Runtime and full dependency audit remain pending.
