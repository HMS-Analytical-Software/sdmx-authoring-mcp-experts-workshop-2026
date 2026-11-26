# Agent instructions

## Purpose

This repository is an evaluation-oriented FastMCP server for authoring SDMX artefacts in an FMR registry. Prefer small, verified changes over broad refactors.

## Repository contracts

Read [`docs/architecture/README.md`](docs/architecture/README.md) and the relevant
ADRs before changing repository structure, FMR boundaries, mutation semantics,
URN handling, or the integration harness.

- `server.py` contains MCP transport wrappers only; domain behavior belongs in sibling modules.
- All FMR I/O goes through `FmrClient`.
- Reference maintainable artifacts by URN; do not embed nested registry objects.
- Preserve create duplicate checks, same-version fetch/merge/resubmit updates, and `dry_run` behavior.
- Raise clear `ValueError` messages for caller-correctable validation failures.

## Required checks

Run fast gates after every change:

```bash
uv sync --locked --group dev
uv run basedpyright
uv run ruff check .
uv run ruff format --check .
uv run pytest -q -m "not fmr_integration"
```

Run the complete FMR-backed evaluation when behavior, serialization, or registry integration may be affected:

```bash
./sandbox/run.sh test -q
```

Basedpyright is the production-module baseline. It intentionally excludes tests
initially and suppresses unknown values attributable to dynamic MCP JSON and
untyped `pysdmx` members; incompatible arguments, invalid casts, attribute
errors, unreachable code, and invalid returns remain enabled.

`./sandbox/run.sh test` is authoritative because it sets `FMR_REQUIRED=1`, resets disposable FMR state, and reports failure if infrastructure cannot start. Never describe skipped FMR tests as passing.

## Change discipline

- Keep `uv.lock` committed and use `uv --locked`/`uv sync --locked` in automation.
- Do not add a moving container tag to the sandbox default. Explicit, tested version pins are required.
- Keep generated Docker/database state, credentials, and logs out of Git.
- Update user-facing behavior and limitations in `README.md` when tools or commands change.
- Run the narrowest relevant test first, then the complete required tier.
