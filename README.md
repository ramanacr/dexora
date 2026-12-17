# Dexora — reference implementation (P0–P6)
AI-assisted Android application intelligence. Understand. Transform. Verify.

MIT-licensed project. Dexora is a dependency-free Python reference implementation, not the planned .NET 10 product. It builds and modifies only the project-owned Android fixture. No generic APK support, production signing or security bypasses are implemented, and it is not a security boundary for hostile APKs.

## Phases
- P0 fixture build/transform/verify: docs/P0-INTEGRATION.md
- P1 SQLite application index: docs/P1-INDEX.md
- P2 structured transformations with semantic matching: docs/P2-TRANSFORM.md
- P3 plan generation with hash-bound human approval (offline planner; optional Claude planner): docs/P3-PLAN.md
- P4 regression matrix through build, sign and emulator: docs/P4-REGRESSION.md
- P5 cross-version migration benchmark (fixture v2): docs/P5-MIGRATION.md
- P6 `dexora` CLI and stdio MCP server: docs/P6-CLI-MCP.md

The P0-D gates remain binding before any redistribution, production use or untrusted input: static glibc LGPL relinking, full NOTICE bundle, legal review and native advisories for the AAPT binaries.

## Verification
Run `python -m unittest discover -s tests -v`.
For Android integration install JDK 17 or 21, SDK platform 35, build tools 35.0.0, platform-tools and a verified Apktool JAR. These versions are proposed, not integration-validated.
Run `python -m dexora.pipeline --sdk <sdk-path> --apktool-jar <jar-path> --matrix specs/regression --benchmark specs/benchmark --output out-static`.
For runtime verification add `--emulator emulator-5554` using a fresh dedicated emulator. Never use a personal device. Each run creates a disposable key; use a fresh snapshot to avoid signature conflicts. Output directory must not exist.

The runner builds an original APK, unchanged roundtrip control and patched APK. It checks signatures, alignment, decoded content and optional UI smoke tests. The expected changes are label Dexora Verified and MODE: LARGE; UNCHANGED: READY must remain visible.
Integration is verified in CI on a dedicated API 35 emulator (see docs/P0-INTEGRATION.md). No APKs or keys are distributed.

See AGENTS.md and docs/ARCHITECTURE.md. Trademark clearance remains pending.

CI integration uses a dedicated API 35 emulator with font scale fixed at 1.0. For manual runtime checks, configure font scale 1.0 on the dedicated emulator only. A fixture accessibility readback reports actual TextView pixels; the external verifier independently computes expected pixels from ADB density. Screenshots and XML are evidence, not production APKs. See docs/P0-INTEGRATION.md.
