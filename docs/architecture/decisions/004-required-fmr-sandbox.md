# ADR 004: Require an isolated FMR tier for integration verification

- **Status:** Accepted
- **Date:** 2026-11-26

## Context

The repository exists partly to evaluate FMR authoring behavior. A substantial portion of its test suite previously depended on a developer-managed FMR and skipped when the service was absent. That could produce a successful result even though registry behavior was not exercised.

Cloud agents and CI need a fresh-clone workflow with public dependencies, repeatable state, and clear failure semantics.

## Decision

Maintain a standalone sandbox under `sandbox/` using explicitly pinned public FMR and database images. The sandbox restores a small agency baseline, waits for real registry readiness, and supports resettable disposable volumes.

Categorize FMR-dependent tests with `fmr_integration`.

- Fast CI runs exclude the integration marker.
- The dedicated FMR CI job runs `sandbox/run.sh test` and requires FMR through `FMR_REQUIRED=1`.
- Optional local execution may skip FMR tests when the service is unavailable.
- Sandbox/required mode must fail on image, bootstrap, readiness, or test failures.

Do not make `latest` the sandbox default. Version updates are intentional changes and must be verified through the complete integration suite.

## Consequences

### Positive

- Cloud agents can establish and validate registry behavior without sibling repositories or private registry access.
- CI cannot mistake an absent FMR for passing integration coverage.
- Repeated evaluations begin from a known baseline and clean disposable state.
- Dependency changes to FMR are reviewable and reproducible.

### Negative

- Integration CI is slower and requires Docker Compose availability.
- Public image and seed compatibility must be maintained.
- The seed data is not a replacement for production-like scale or migration testing.

## Alternatives considered

- **Reuse a long-running shared FMR:** faster startup, but mutable and prone to state leakage and cross-agent interference.
- **Mock all FMR behavior:** faster, but cannot verify real reference validation or FMR/pysdmx serialization compatibility.
- **Use `latest`:** easier upgrades, but nondeterministic and could break evaluation without code changes.
