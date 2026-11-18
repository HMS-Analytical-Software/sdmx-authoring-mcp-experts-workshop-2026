# Subtask 07 (review): Wiring + docs

Read [`../00-shared-context.md`](../00-shared-context.md) and [`dev.md`](dev.md) first. This is the
final integration checkpoint — treat it as the last line of defence before this whole effort is
considered complete.

## Checklist

1. **Completeness**: every public function in `concept_schemes.py`, `data_structures.py`,
   `dataflows.py`, `representation_maps.py`, `structure_maps.py` has a corresponding `@mcp.tool()`
   wrapper in `server.py`. Go through each module file and cross-check — don't just trust the count
   in `dev.md`.
2. **Wrapper correctness**: each wrapper's parameter list matches the underlying module function
   (minus `client`), defaults match, return type annotation matches. Each wrapper calls `_client()`
   and forwards all parameters positionally/by-name correctly (a copy-paste error swapping two
   same-typed parameters, e.g. `source`/`target`, would be easy to miss — check carefully).
3. **No existing tool was modified**, renamed, or had its behaviour changed. Existing
   `list_agencies`/`create_agency`/.../`update_codelist` wrappers are untouched.
4. **Docstrings**: new tool docstrings are user-facing and concise, matching the existing tools'
   tone — not a dump of internal implementation notes from the `dev.md` files.
5. **Instructions string**: updated, mentions the build order and the
   `get_dataflow_structure`-for-discovery tip, without becoming a wall of text out of proportion
   with the existing instructions.
6. **README**: new "Mapping workflow" section present, concise, matches existing doc style/length.
7. **Full test suite**: run `uv run pytest` (or equivalent) across the **entire** `tests/`
   directory yourself (not just the new files) and confirm:
   - [ ] All existing tests (`test_agencies.py`, `test_codelists.py`) still pass unmodified.
   - [ ] All new tests (`test_concept_schemes.py`, `test_data_structures.py`, `test_dataflows.py`,
     `test_representation_maps.py`, `test_structure_maps.py`) pass.
   - [ ] No id collisions between test files (if any test fails due to "already exists" errors that
     look like cross-file collisions, flag the specific id and which two files clash).
   - [ ] If FMR is unreachable to you, say so explicitly and note that this checklist item is
     unverified rather than silently marking it as passed.
8. **`get_errors`** across the whole `sdmx-authoring-mcp/` folder (not just `server.py`) — confirm
   no lingering issues from any earlier subtask that slipped through.

## Output

✅/❌ per item with specifics. End with an explicit APPROVE or CHANGES-NEEDED verdict for the
**entire feature**, not just this subtask — this is the final gate before considering the whole
"mapping workflow" effort done. If you find issues that trace back to an earlier subtask's module
(not just the wiring itself), name the subtask/file/function responsible so it's clear where the
fix belongs.
