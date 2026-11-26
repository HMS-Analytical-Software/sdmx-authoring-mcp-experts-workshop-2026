# ADR 001: Use flat sibling modules and direct execution

- **Status:** Accepted
- **Date:** 2026-11-26

## Context

The repository is intended for evaluation and agent-assisted development. The MCP server must be easy to inspect and start without a package publication step. Most modules are independently scoped around one SDMX artefact family.

## Decision

Keep Python modules as flat siblings at the repository root. Keep `server.py` as the executable FastMCP entry point and domain modules as direct imports. Continue to run with `uv run server.py` and configure tests to put the repository root on the Python path.

Dependencies are declared in both the project metadata and the server's PEP 723 script block so direct execution remains supported. Do not introduce a src-layout/package refactor solely for convention.

## Consequences

### Positive

- A fresh checkout has a short path to running and inspecting the server.
- Domain changes can be assigned independently.
- The transport surface is visibly separated from implementation logic.
- Agents can discover module ownership without package indirection.

### Negative

- Imports assume the repository root is the working/import context.
- The project is not currently intended to be built and published as an installable Python package.
- Larger future applications may eventually justify a package layout.

## Alternatives considered

- **Installable `src/` package:** clearer distribution model, but adds packaging and installation work without current value.
- **Single server module:** simplest startup, but makes domain behavior and review ownership difficult to separate.
