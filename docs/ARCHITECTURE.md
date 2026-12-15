# P0 architecture
AAPT2 + javac + D8 → original signed fixture → Apktool decode → exact resource and Smali transformation → rebuild → zipalign → apksigner → re-decode and compare expected content → optional emulator UI smoke checks.
The core rejects unknown or ambiguous method shapes, manifest permission changes, unexpected resource values, unsafe ZIP paths, multidex and native libraries. It is not a security boundary for hostile inputs. Future untrusted analysis requires isolated processes, resource limits, no network and explicit authorization.
P0-A: local transformation tests (27 tests passed in the packaged prototype).
P0-B: actual APK reconstruction and signing (pending).
P0-C: emulator verification (pending).
P0-D: clean repeat and dependency audit (pending).
P1: SQLite application intelligence index. P2: structured transformations and semantic matching. P3: AI plan generation with approval. P4: broad regression verification. P5: cross-version migration benchmark. P6: CLI/MCP productization.
Reproducibility means semantic equivalence, not identical APK hashes; disposable keys and timestamps differ. UI text smoke tests do not independently verify font size.
