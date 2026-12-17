# P0 architecture
AAPT2 + javac + D8 → original signed fixture → Apktool decode → exact resource and Smali transformation → rebuild → zipalign → apksigner → re-decode and compare expected content → optional emulator UI smoke checks.
The core rejects unknown or ambiguous method shapes, manifest permission changes, unexpected resource values, unsafe ZIP paths, multidex and native libraries. It is not a security boundary for hostile inputs. Future untrusted analysis requires isolated processes, resource limits, no network and explicit authorization.
P0-A: local transformation tests (33 tests passed in the published CI revision).
P0-B: actual APK reconstruction and signing (passed on fixture).
P0-C: emulator verification (passed twice on dedicated API 35 AVDs).
P0-D: clean repeat (passed); dependency audit pending final review.
P1: SQLite application intelligence index (implemented; see docs/P1-INDEX.md). P2: structured transformations and semantic matching (implemented; see docs/P2-TRANSFORM.md). P3: AI plan generation with approval (implemented; see docs/P3-PLAN.md). P4: broad regression verification (implemented; see docs/P4-REGRESSION.md). P5: cross-version migration benchmark (implemented; see docs/P5-MIGRATION.md). P6: CLI/MCP productization (implemented; see docs/P6-CLI-MCP.md).
Reproducibility means semantic equivalence, not identical APK hashes; disposable keys and timestamps differ. UI text smoke tests do not independently verify font size.
