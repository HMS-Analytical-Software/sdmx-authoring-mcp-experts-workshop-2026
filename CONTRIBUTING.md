# Contributing

This is an experimental evaluation repository; changes should remain small, testable, and focused.

## Before changing code

Read [`AGENTS.md`](AGENTS.md) for repository contracts and the [architecture overview](docs/architecture/README.md) for consequential design decisions.

## Development checks

Use the locked development environment:

```bash
uv sync --locked --group dev
uv run basedpyright
uv run ruff check .
uv run ruff format --check .
uv run pytest -q -m "not fmr_integration"
```

For changes affecting FMR, serialization, or authoring behavior, run:

```bash
./sandbox/run.sh test -q
```

The sandbox requires Docker and uses development-only credentials. Never report skipped FMR tests as passing.

The basedpyright command covers production modules only. Its baseline suppresses
unknown types from `pysdmx` and MCP JSON while retaining actionable
argument, member-access, cast, reachability, and return-type diagnostics. The
pull-request type job is intentionally non-blocking while the baseline matures.

To make type checking blocking:

- [ ] expand coverage to tests after typed fixtures are available;
- [ ] eliminate or narrowly document each remaining unknown-type suppression;
- [ ] verify basedpyright is clean on supported Python and dependency versions;
- [ ] remove `continue-on-error` from the type-check job after stakeholder review.

## Pull requests

- Keep the change narrowly scoped and explain its evaluation purpose.
- Add or update tests for changed behavior.
- Update user-facing documentation and architecture decisions when applicable.
- Keep `uv.lock` committed when dependencies change.
- Do not commit secrets, generated registry state, local logs, or environment files.

GitHub Actions runs the fast and required FMR integration gates for pull requests.
