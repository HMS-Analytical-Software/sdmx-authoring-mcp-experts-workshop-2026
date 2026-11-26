# Architecture decision records

ADRs are added for decisions that have durable impact on repository structure, runtime behavior, or verification quality. They are not a record of routine implementation details.

Each record has one of these statuses:

- **Accepted** — current repository direction;
- **Superseded** — replaced by a later ADR;
- **Deprecated** — retained for history but no longer recommended.

New records increment the numeric prefix. An ADR that changes an accepted decision should supersede it explicitly rather than silently editing its original meaning.

| ADR | Decision |
|---|---|
| [001](001-flat-sibling-modules.md) | Flat sibling modules and direct execution |
| [002](002-fmr-boundary-and-mutation-model.md) | Central FMR client and fetch-merge-resubmit mutations |
| [003](003-urn-references.md) | URN references rather than embedded artefacts |
| [004](004-required-fmr-sandbox.md) | Required, isolated FMR integration tier |
