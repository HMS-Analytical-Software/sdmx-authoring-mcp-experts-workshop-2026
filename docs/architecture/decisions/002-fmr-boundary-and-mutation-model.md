# ADR 002: Centralize FMR access and resubmit merged artefacts

- **Status:** Accepted
- **Date:** 2026-11-26

## Context

Authoring tools need to read and mutate several SDMX maintainable artefact types. `pysdmx` provides common behavior, but some collection reads require direct FMR REST requests. Writes replace complete maintainable artefacts rather than relying on a repository-specific patch protocol.

A scattered HTTP/model implementation would make MCP tool behavior difficult to test and review consistently.

## Decision

All registry I/O passes through `FmrClient`.

Mutation semantics are:

1. Validate caller input locally.
2. For creates, probe the requested id/version and reject duplicates.
3. Fetch the current maintainable artefact for updates.
4. Merge additions and partial modifications in Python.
5. Submit the complete artefact at the same id/version through `FmrClient.submit`.
6. For `dry_run=true`, serialize the exact intended payload but do not POST it.

`server.py` and domain modules must not establish independent FMR clients or duplicate HTTP submission logic.

## Consequences

### Positive

- Registry transport, authentication, parsing, and serialization have one owner.
- Update behavior is explicit and can be tested with model doubles as well as FMR.
- Dry runs exercise the same serialization path as real writes.
- Missing objects and collisions have consistent, actionable errors.

### Negative

- Fetch-merge-resubmit can race with concurrent writers.
- Domain updates need to preserve fields that callers did not modify.
- FMR compatibility changes are concentrated in one boundary, but still require integration coverage.

## Alternatives considered

- **Direct FMR calls from each domain module:** simple locally, but duplicates transport and error policy.
- **Server-side patch operations:** not consistently available for the supported model set.
- **Version-on-update automatically:** would make tool behavior less predictable and could create unintended artefact history.
