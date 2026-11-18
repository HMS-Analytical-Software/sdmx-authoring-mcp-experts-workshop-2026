# Subtask 04 (review): `dataflows.py`

Read [`../00-shared-context.md`](../00-shared-context.md) and [`dev.md`](dev.md) first.

## Checklist

1. **`list_dataflows`**: calls `client.get_dataflows(agency)` correctly; dict shape matches
   `dev.md`; does not crash if `description`/`name` are `None`.
2. **`get_dataflow_structure`**:
   - [ ] Passes through to `client.get_dataflow_structure(agency, dataflow_id, version)` — confirm
     this internally requests `detail="schema"` (via subtask 01's `FmrClient` method — if that
     method forgot `detail="schema"`, `.components` would come back empty; flag this as a subtask
     01 regression if so, and check it here too).
   - [ ] `role` mapping (`Role.DIMENSION`/`ATTRIBUTE`/`MEASURE` -> `"dimension"`/`"attribute"`/`"measure"`)
     is correct and doesn't crash on whichever representation (`Role` enum vs plain string) the
     installed pysdmx actually returns — check this was verified against real/test output, not just
     assumed.
   - [ ] `NotFound` is caught and re-raised as `ValueError` with agency/id/version in the message.
3. **`create_dataflow`**:
   - [ ] `data_structure` dict-or-str resolution uses `urn.build_urn("DataStructure", ...)`
     correctly for the dict case, and is used as-is for the str case.
   - [ ] Never fetches/embeds the actual `DataStructureDefinition` object — only ever builds/uses a
     URN string, per shared-context convention #6.
   - [ ] Duplicate-create is actually rejected (confirm the existence probe is correct — e.g. check
     it's not accidentally checking the wrong id or always returning "not found").
4. **No `update_dataflow`** was added (out of scope per `dev.md` — flag if the dev added one anyway,
   as unrequested scope creep, unless it's trivially correct and harmless; use judgement but note it
   either way).
5. **`_submit_result`** present, correct 4-key shape.
6. **Tests** (`tests/test_dataflows.py`):
   - [ ] Fully self-contained (builds its own ConceptScheme/Codelist/DSD fixture chain, doesn't
     assume pre-existing registry content).
   - [ ] Asserts `get_dataflow_structure`'s returned components actually match what the DSD fixture
     was built with (not just "returns something").
   - [ ] `dry_run` non-mutation actually re-fetches and asserts no change.
   - [ ] Test ids scoped/prefixed to avoid collisions.
7. Run `get_errors` on both files. If FMR is reachable, run the tests yourself and report actual
   pass/fail.

## Output

✅/❌ per item with specifics. End with explicit APPROVE or CHANGES-NEEDED.
