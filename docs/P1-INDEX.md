# P1: SQLite application intelligence index

Owner GO for P1 given 17 December 2026 (goal: continue all phases to completion). The implementation stays in the dependency-free Python reference used by P0: the verified build, sign and emulator harness exists only there. Porting to .NET 10 is a separate later decision.

## What it does
`python -m dexora.index build <decoded-dir> <db>` reads an Apktool-decoded tree (text only, nothing executed or extracted) and writes a SQLite database atomically. It refuses to overwrite an existing database.

| Table | Content |
|---|---|
| `meta` | schema version, tool, source digest |
| `files` | path, kind, SHA-256, size (`apktool.yml` hashed on the indexed keys only) |
| `app` | package, version, min/target SDK, resolved label |
| `components`, `intent_filters`, `permissions` | manifest structure (component names fully qualified) |
| `resources` | type, name, qualifier, public ID, value (values XML) or file path |
| `xml_refs` | `@type/name` references from manifest/resource XML |
| `classes`, `interfaces`, `fields` | smali class structure |
| `methods` | per-method signature, return type, registers, instruction count, register-independent opcode `shape`, body hash |
| `instructions` | ordered opcodes/operands (labels, debug info, annotations and payload contents excluded) |
| `refs` | per-instruction references: `invoke`, `field`, `type`, `string`, `resource_id`, resolved `resource` |

Queries: `summary`, `string_usages`, `resource_usages`, `callers`, `methods_by_shape`; `python -m dexora.index query <db> <sql>` opens the database read-only.

## Determinism
Rows are inserted in sorted order with method IDs assigned in (class, name, descriptor) order. `index.digest()` hashes table rows in sorted order, so it is independent of SQLite file layout and version. CI requires both static repeats to produce identical digests for the original, roundtrip and patched trees, and the roundtrip index to equal the original's.

## Safety
Symlinks, DTD/entity declarations, malformed XML, oversized files (>8 MiB), more than 20,000 files, duplicate resource definitions, and smali files with zero or multiple classes or unterminated methods are all rejected. The indexer is not a security boundary for hostile APKs. P1 scope remains the project-owned fixture, and the P0-D binding gates still apply.

## Verification
- Unit tests (`tests/test_index.py`) run against a hand-written synthetic tree (`tests/data/synthetic-decoded/`) and, once captured, against the real decoded fixture (`tests/data/fixture-decoded/`).
- The pipeline indexes the decoded original, the rebuilt roundtrip and the rebuilt patched APK, and requires `index.fixture_facts()` to equal the expected facts exactly. Expected facts: `useLargeText()Z` has shape `const/4 0x0|return` before the patch and `const/4 0x1|return` after; its only caller is `onCreate`; the label changes to "Dexora Verified"; there are no permissions.
- Static CI artifacts include `index-*.db` and the decoded text tree (`decoded-original/`, no APKs or binaries) for review.
