# Subtask 01 (review): URN helper + FmrClient read methods

You are reviewing another agent's implementation of subtask 01. You did **not** write this code —
review it critically and independently. Read [`../00-shared-context.md`](../00-shared-context.md)
first for full context, then read [`dev.md`](dev.md) to see exactly what was asked for.

## Checklist

1. **`urn.py`**
   - [ ] Exists, exports `build_urn(sdmx_class, agency, id_, version) -> str`.
   - [ ] Output format is exactly `f"{sdmx_class}={agency}:{id_}({version})"` — compare against
     at least one real example already in the pysdmx codebase conventions (e.g.
     `RepresentationMap={agency}:{id}({version})` pattern mentioned in shared context). No
     extra logic, no validation, no side effects.

2. **`fmr_client.py` additions** — for each of the 10 new methods, verify:
   - [ ] `get_concept_scheme` / `list_concept_schemes` — mirrors `get_codelist`/`list_codelists`
     exactly (same URL pattern, same `Accept` header, same 404 → `[]` handling, same
     `isinstance` filter). Wrong REST path segment (must be `conceptscheme`) is a hard fail.
   - [ ] `get_data_structure` / `list_data_structures` — uses `get_data_structures` (plural,
     wildcard-capable) correctly; `get_data_structure` raises when the result list is empty rather
     than crashing on `[0]` of an empty list; `list_data_structures` does **not** use the REST
     workaround (it shouldn't need to — `get_data_structures` natively supports `"*"`).
   - [ ] `get_dataflows` / `get_dataflow_structure` — `get_dataflow_structure` passes
     `detail="schema"` (without this, `.components` will be empty/None — check this isn't
     forgotten).
   - [ ] `get_structure_map` / `list_structure_maps` — REST path segment is `structuremap`.
   - [ ] `get_representation_map` / `list_representation_maps` / `get_multi_representation_map` /
     `list_multi_representation_maps` — REST path segment is `representationmap` for all four
     (both representation-map and multi-representation-map artefacts share this one FMR structure
     type and are disambiguated only by Python `isinstance` after parsing — confirm the dev didn't
     invent a different/wrong path segment for the multi variant).
   - [ ] `get_representation_map` raises `ValueError` (not a silent wrong-type return) when the
     result is actually a `MultiRepresentationMap`, and vice versa for
     `get_multi_representation_map`.
   - [ ] No existing method (`get_codelist`, `list_codelists`, `get_agencies`, `submit`, etc.) was
     modified, renamed, or had its behaviour changed.
   - [ ] Imports added at the top of the file are correct and don't shadow/duplicate existing
     imports; no unused imports left behind.

3. **Style/conventions**
   - [ ] New methods follow the existing docstring verbosity (compare line-by-line against
     `get_codelist`/`list_codelists`) — not over-documented, not under-documented.
   - [ ] No business logic (validation, create/update merge logic) leaked into this file — that
     belongs in subtasks 02–06's modules, not here.

4. **Verification**
   - [ ] Run `get_errors` on `fmr_client.py` and `urn.py` yourself — confirm clean.
   - [ ] Spot-check one REST-workaround method by reading it side-by-side with
     `FmrClient.list_codelists()` line by line; flag any divergence.

## Output

Write your findings as a short list: ✅ items that pass, ❌ items that fail with a concrete fix
needed. If everything passes, say so explicitly and approve. Do not fix the code yourself — report
back for the dev agent (or a human) to address.
