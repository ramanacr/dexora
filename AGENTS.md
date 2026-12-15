# Coding-agent instructions
Owner is decision maker. Researcher → Architect → Implementer → Reviewer. Use feature branches and PRs. Do not merge without approval.
Complete P0 before P1: establish tool provenance, run unit tests, execute fixture build/decode/rebuild/align/sign, run dedicated emulator tests, capture logs and screenshots, independently check font size, repeat cleanly and audit exact dependency licenses. Do not weaken assertions. Record evidence, failures and residual risks. Stop for owner GO/NO-GO.
Only the project-owned fixture is in scope. No arbitrary third-party APKs, permission changes, integrity bypasses, production signing, personal devices or distribution of patched APKs. Never commit secrets, APKs or signing material. Use deterministic analysis and targeted context to minimize model tokens.
Preserve the existing MIT license. Proposed product architecture remains .NET 10; Python is a temporary P0 reference.
