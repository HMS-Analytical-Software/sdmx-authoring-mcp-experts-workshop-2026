# Architecture

## Purpose

`sdmx-authoring-mcp` is an evaluation-oriented Python MCP server that exposes SDMX authoring operations backed by a Fusion Metadata Registry (FMR). It favors explicit behavior, inspectable payloads, and repeatable registry tests over production deployment concerns.

## Runtime path

```mermaid
flowchart LR
    Client[MCP client] --> Server[server.py FastMCP tools]
    Server --> Logic[Domain modules]
    Logic --> FMR[FmrClient]
    FMR --> PySDMX[pysdmx models and RegistryClient]
    PySDMX --> HTTP[FMR SDMX-REST endpoints]
    HTTP --> Registry[Sandbox or deployed FMR]
```

## Components

### Transport surface

`server.py` registers MCP tools and constructs an `FmrClient` per call. It should contain only schemas, docstrings, and delegation. MCP protocol tests verify tool discovery and dispatch without a network transport.

### Domain modules

The flat sibling modules implement one SDMX area each: agencies, codelists, concept schemes, data structures, dataflows, representation maps, and structure maps. They construct and merge `pysdmx` models, validate caller input, and return stable dictionaries suitable for MCP serialization.

`urn.py` and `facet_utils.py` contain shared conversion behavior rather than registry access.

### FMR boundary

`fmr_client.py` is the single registry I/O boundary. It:

- reads through `pysdmx.api.fmr.RegistryClient` where supported;
- uses direct SDMX-REST calls for collection listings that `RegistryClient` does not expose consistently;
- serializes submissions as SDMX-ML 3.0 through `pysdmx`;
- posts mutations to FMR's secure structure endpoint;
- returns a stable `SubmissionResult` shape.

### Configuration

`config.py` loads environment-driven settings. Development defaults are suitable for the local sandbox but must be overridden outside disposable environments.

### Test harness

Tests are split by intent:

- **Fast tests** exercise pure behavior and MCP discovery/dispatch; CI selects these with `-m "not fmr_integration"`.
- **FMR integration tests** use the `fmr_client` fixture and are marked `fmr_integration` during collection.
- `sandbox/run.sh test` resets and starts a pinned FMR plus MariaDB, seeds required agencies, runs tests with `FMR_REQUIRED=1`, and removes disposable state.

An unreachable FMR may skip only in optional local mode. Harness and CI runs require FMR and fail rather than becoming false green.

## Authoring semantics

- Creates first probe the requested agency, id, and version and reject duplicates.
- Updates fetch the existing model, merge requested additions or modifications in Python, and resubmit the same id/version.
- Mutating tools support `dry_run=true`, which serializes but does not POST.
- Maintainable references are URNs or coordinate dictionaries resolved to URNs. Full related objects are not embedded.
- Validation failures are exposed as clear `ValueError` messages at the tool boundary.

## External dependencies and limitations

- `pysdmx` controls supported model construction and SDMX-ML serialization.
- The public FMR container and MariaDB provide the integration environment; the sandbox is for evaluation, not production operation.
- The FMR seed is a small baseline required by the current fixtures, not a full production dataset.
- Some `pysdmx` SDMX-ML round trips do not preserve all input attributes; known examples are documented in the root README.
- The flat module layout intentionally favors direct `uv run server.py` execution and low packaging overhead.

## Decision records

Consequential architectural choices are recorded in [`decisions/`](decisions/):

1. [Flat sibling modules and direct execution](decisions/001-flat-sibling-modules.md)
2. [Central FMR client and fetch-merge-resubmit mutations](decisions/002-fmr-boundary-and-mutation-model.md)
3. [URN references rather than embedded artefacts](decisions/003-urn-references.md)
4. [Required, isolated FMR integration tier](decisions/004-required-fmr-sandbox.md)

## Documentation precedence

For current maintenance, use `AGENTS.md`, this architecture overview, the ADRs,
the root README, current tests, and executable quality checks as the sources of
truth.
