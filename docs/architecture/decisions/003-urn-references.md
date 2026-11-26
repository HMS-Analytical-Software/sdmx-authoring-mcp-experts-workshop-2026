# ADR 003: Use URN references instead of embedding maintainable artefacts

- **Status:** Accepted
- **Date:** 2026-11-26

## Context

SDMX structures refer to other maintainable artefacts. `pysdmx` can represent some relationships using objects or strings, but embedding fetched objects duplicates ownership, increases payload coupling, and obscures whether the referenced artefact exists independently in FMR.

MCP callers naturally provide JSON and need a predictable reference shape.

## Decision

Maintainable cross-artefact references are represented as URNs in submitted models. Public inputs may accept either a raw URN string or a coordinate object containing `agency`, `id`, and `version`; coordinate inputs are converted with `urn.py`.

Domain logic must not fetch a referenced maintainable artefact merely to embed it into another model. FMR resolves and validates independent references during submission.

## Consequences

### Positive

- Payloads remain explicit and compact.
- Ownership and version identity are clear.
- Callers can inspect references without receiving nested SDMX models.
- URN serialization is consistent across concept, data structure, dataflow, and mapping workflows.

### Negative

- Referenced artefacts must already exist at submission time.
- Validation errors can depend on registry state rather than only local JSON shape.
- Coordinate and URN forms need consistent conversion and error handling.

## Alternatives considered

- **Embedded objects:** convenient for isolated construction but creates duplicated state and surprising serialization behavior.
- **Only coordinate dictionaries:** easier JSON typing, but less convenient for callers copying existing SDMX URNs.
- **Only raw URNs:** concise, but shifts all parsing and construction burden to clients.
