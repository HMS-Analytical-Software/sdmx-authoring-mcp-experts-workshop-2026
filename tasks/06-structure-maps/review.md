# Subtask 06 (review): `structure_maps.py`

Read [`../00-shared-context.md`](../00-shared-context.md) and [`dev.md`](dev.md) first. This is the
capstone module — review it with the most scrutiny of all subtasks, especially the
`MultiComponentMap` handling (it was explicitly called out as required, not optional, so check it
wasn't shortchanged).

## Checklist

1. **All 5 rule types implemented in `_dict_to_map_rule`**: `component`, `multi_component`,
   `fixed_value`, `implicit`, `date_pattern`. None stubbed, none raising `NotImplementedError`.
2. **`multi_component` specifically**:
   - [ ] `source`/`target` correctly built as lists (not accidentally joined into a single string
     or left as whatever type the input dict had).
   - [ ] `representation_map` reference resolves to a URN that points at a
     **`MultiRepresentationMap`** (created via subtask 05's multi variant), not a plain
     `RepresentationMap` — conceptually these must not be mixed up. Check the test actually
     exercises this distinction (creates a real `MultiRepresentationMap` fixture and references it),
     rather than just reusing a singular `RepresentationMap`'s id, which would be a silent
     spec-violation that might not even fail at submit time.
3. **`_map_rule_to_dict` round-trip**: for each of the 5 rule types, confirm (ideally by reading
   actual test assertions, not just source code) that creating a `StructureMap` with that rule and
   then calling `get_structure_map` returns a dict with the correct `"type"` and fields — not just
   "doesn't crash".
4. **URN convention (#6)**: `representation_map` references are resolved to URN strings, never an
   embedded `RepresentationMap`/`MultiRepresentationMap` object; same for
   `source_structure`/`target_structure` -> `Dataflow`/`DataStructure` URNs.
5. **Update semantics**:
   - [ ] Matching key is `str(rule.target)` consistently on both the existing-rules side and the
     incoming-dict side (check the `multi_component` case specifically — `d["target"]` is a
     `list[str]`, so it must go through `str(...)` the same way the existing rule's `.target` does,
     or the match will silently fail to find rules that should match).
   - [ ] `add_maps` rejects existing targets; `modify_maps`/`remove_map_targets` require existing
     targets — check this is enforced for **every** rule type, not just the simple ones.
   - [ ] Version not bumped.
6. **Duplicate-create rejected.**
7. **`_submit_result`** present, correct shape.
8. **Tests** (`tests/test_structure_maps.py`):
   - [ ] Builds the full fixture chain itself (ConceptScheme -> Codelist -> DSD -> 2 Dataflows,
     RepresentationMap, MultiRepresentationMap) rather than assuming anything pre-exists.
   - [ ] Exercises **all 5 rule types** in the create test, not just 1-2.
   - [ ] Update add/modify/remove each tested with both a success case and a rejected-misuse case.
   - [ ] `dry_run` non-mutation verified by re-fetching.
   - [ ] Test ids scoped/prefixed, and checked against subtasks 02-05's test files for id
     collisions (list_dir the other test files and grep for id prefixes if unsure).
9. Run `get_errors` on both files. If FMR is reachable, run the tests yourself — this module is
   complex enough that "the code looks right" is not sufficient; insist on actually seeing it pass.
10. Check whether the dev noted any ambiguity about `ComponentMap`/`MultiComponentMap` class
    hierarchy or `.values` round-trip shape (per `dev.md`'s closing note) — if so, verify their
    resolution was correct by checking the actual pysdmx source/behaviour yourself rather than
    trusting the note at face value.

## Output

✅/❌ per item with specifics, with extra scrutiny called out explicitly for `multi_component`
handling. End with explicit APPROVE or CHANGES-NEEDED.
