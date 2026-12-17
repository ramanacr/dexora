# Dexora — P0 technical feasibility
AI-assisted Android application intelligence. Understand. Transform. Verify.

MIT-licensed project. P0 is a dependency-free Python reference implementation, not the planned .NET 10 product. It builds and modifies only the project-owned Android fixture. No AI, generic APK support, production signing or security bypasses are implemented.

## Verification
Run `python -m unittest discover -s tests -v`.
For Android integration install JDK 17 or 21, SDK platform 35, build tools 35.0.0, platform-tools and a verified Apktool JAR. These versions are proposed, not integration-validated.
Run `python -m dexora.pipeline --sdk <sdk-path> --apktool-jar <jar-path> --output out-static`.
For runtime verification add `--emulator emulator-5554` using a fresh dedicated emulator. Never use a personal device. Each run creates a disposable key; use a fresh snapshot to avoid signature conflicts. Output directory must not exist.

The runner builds an original APK, unchanged roundtrip control and patched APK. It checks signatures, alignment, decoded content and optional UI smoke tests. The expected changes are label Dexora Verified and MODE: LARGE; UNCHANGED: READY must remain visible.
Actual APK integration remains unverified. No APKs or keys are distributed.

See AGENTS.md and docs/ARCHITECTURE.md. Trademark clearance remains pending.

CI integration uses a dedicated API 35 emulator with font scale fixed at 1.0. For manual runtime checks, configure font scale 1.0 on the dedicated emulator only. A fixture accessibility readback reports actual TextView pixels; the external verifier independently computes expected pixels from ADB density. Screenshots and XML are evidence, not production APKs. See docs/P0-INTEGRATION.md.
