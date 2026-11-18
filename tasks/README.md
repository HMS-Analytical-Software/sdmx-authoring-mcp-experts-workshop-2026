# Mapping-workflow tasks

This folder breaks the "SDMX dataflow mapping workflow" feature (see the parent repo's
conversation history / design notes) into independently assignable subtasks. Each subtask has:
- `dev.md` — instructions for the agent that **implements** the subtask.
- `review.md` — instructions for a **different** agent that **reviews** the implementation
  afterwards, independently and critically.

**Always use a different agent (or at minimum a fresh context/session) for `dev.md` vs. `review.md`
within the same subtask** — the reviewer should not simply trust the implementer's own account of
what it did.

Start every subtask (dev or review) by reading [`00-shared-context.md`](00-shared-context.md) in
full — it has the architecture, conventions, and pysdmx API reference shared by all subtasks.

## Order and dependencies

```
01-fmr-client-and-urn        (no deps — do first)
   │
   ├──> 02-concept-schemes
   │       │
   │       └──> 03-data-structures
   │                │
   │                └──> 04-dataflows
   │                         │
   ├──> 05-representation-maps (deps: 01 only — can run in parallel with 02-04)
   │                         │
   │                         └──┬── 06-structure-maps (deps: 04 + 05)
   │                            │
   └────────────────────────────┴──> 07-server-wiring-and-docs (deps: 02-06 all complete)
```

Each subtask's `dev.md` restates its own dependencies at the top — treat the diagram above as a
quick-reference, not the authority (the individual files are the authority).

## Workflow per subtask

1. Assign `dev.md` to an implementing agent. It should produce: the new/changed source file(s), a
   new test file, and confirmation that `get_errors` is clean and tests pass (or skip cleanly if no
   FMR is reachable).
2. Assign `review.md` for the same subtask to a **different** agent. It should produce an explicit
   ✅/❌ checklist plus an APPROVE / CHANGES-NEEDED verdict.
3. If CHANGES-NEEDED, route the reviewer's findings back to a (the same or a new) dev agent to fix,
   then re-review. Don't move on to a dependent subtask until its prerequisite is APPROVEd.
4. Subtask 07 is the final integration gate — its review is effectively a review of the whole
   feature, not just the wiring.

## Subtask list

| # | Folder | Produces |
|---|--------|----------|
| 01 | [`01-fmr-client-and-urn/`](01-fmr-client-and-urn/) | `urn.py`, additions to `fmr_client.py` |
| 02 | [`02-concept-schemes/`](02-concept-schemes/) | `concept_schemes.py` + tests |
| 03 | [`03-data-structures/`](03-data-structures/) | `data_structures.py` + tests |
| 04 | [`04-dataflows/`](04-dataflows/) | `dataflows.py` + tests |
| 05 | [`05-representation-maps/`](05-representation-maps/) | `representation_maps.py` + tests |
| 06 | [`06-structure-maps/`](06-structure-maps/) | `structure_maps.py` + tests |
| 07 | [`07-server-wiring-and-docs/`](07-server-wiring-and-docs/) | `server.py` wiring, README update |
