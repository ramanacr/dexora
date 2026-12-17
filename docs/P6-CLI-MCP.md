# P6: CLI and MCP productization

Status: implemented for the project-owned fixture only. Not a security boundary for hostile APKs.

## Install

From a checkout (no runtime dependencies; Python 3.11+):

```bash
pip install .
```

Optional Claude planner: `pip install '.[claude]'` (official `anthropic` SDK). The Android
pipeline (`dexora pipeline`) needs the repository checkout (fixture sources and specs) and the
Android tools described in the README.

## CLI

`dexora <command>` (or `python -m dexora <command>`):

| Command | Purpose |
|---|---|
| `index build/summary/query` | P1 SQLite index (queries open the database read-only) |
| `transform validate/resolve` | P2 spec validation and dry run |
| `plan create/approve/apply` | P3 plans; `approve` is the human step |
| `migrate` | P5 benchmark between two decoded versions |
| `pipeline` | P0/P4/P5 build, sign, verify (`--matrix`, `--benchmark`, `--emulator`) |
| `mcp --root DIR` | P6 stdio MCP server |

## MCP server

`dexora mcp --root <dir>`: JSON-RPC 2.0 over stdio, one message per line; protocol versions
2025-06-18, 2025-03-26 and 2024-11-05. Example client configuration:

```json
{"mcpServers": {"dexora": {"command": "dexora", "args": ["mcp", "--root", "/path/to/workspace"]}}}
```

Tools:

| Tool | Effect |
|---|---|
| `index_summary` | read-only |
| `find_methods` | read-only (filter by return type / used string) |
| `resolve_selector` | read-only; exactly-one semantics |
| `validate_spec` | read-only; validation plus dry run on a temporary copy |
| `create_plan` | writes a new plan JSON (offline planner) with status `PENDING_APPROVAL` |
| `apply_plan` | writes a new output directory; requires a matching human approval record |

Controls:

- **No approve tool.** An AI client can inspect and plan, but approval records are created only
  by a person with `dexora plan approve`. `apply_plan` refuses forged or mismatched approvals,
  tampered plans and index drift (P3 checks).
- **Path confinement.** Every path is resolved inside `--root`; `..`, absolute paths and symlinks
  that leave the root are rejected. Outputs must not already exist; inputs are never modified.
- **Strict arguments.** Unknown, missing or mistyped arguments are rejected. Tool errors are
  returned as `isError` results; unexpected exceptions return a generic JSON-RPC internal error and
  details go to stderr only. Lines over 1 MiB are rejected.
- The MCP planner is offline only; the server makes no network calls.

## Verification

`tests/test_mcp.py`: initialize/list/notifications/errors, read-only tools, plan → forged
approval refused → human CLI approval → apply (input untouched; no overwrite), path confinement
(`..`, absolute, symlink), argument validation, a stdio session including a parse error, and a
real subprocess server via `python -m dexora mcp`. CLI dispatch and the `pyproject.toml` entry
point are tested; `pip install .` was checked locally (`dexora --version` → 0.6.0).
