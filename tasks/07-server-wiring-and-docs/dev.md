# Subtask 07 (dev): Wire everything into `server.py` + docs

**Read [`../00-shared-context.md`](../00-shared-context.md) in full first.**

Depends on: subtasks 01–06 all complete (every new module must already exist and have passing
tests).

## Objective

This is the integration subtask: register every new tool function as an `@mcp.tool()` in
`server.py`, following the exact existing pattern, and document the new workflow in the README. No
new business logic — this subtask is pure wiring + docs.

## 1. `server.py` changes

Open [`../../server.py`](../../server.py). For each new module (`concept_schemes`,
`data_structures`, `dataflows`, `representation_maps`, `structure_maps`):

1. Add `import <module_name>` near the top, alongside the existing `import agencies` /
   `import codelists`.
2. For every public function in that module, add a thin `@mcp.tool()` wrapper directly below the
   existing tools, in the same style as e.g.:
   ```python
   @mcp.tool()
   def list_codelists(agency: str) -> list[dict]:
       """List all codelists maintained by ``agency``."""
       return codelists.list_codelists(_client(), agency)
   ```
   The wrapper's docstring should be a concise, user-facing one-or-two-sentence description (look
   at the existing tool docstrings for the right tone/length — not a copy of the module function's
   internal implementation notes). The wrapper signature should match the module function's
   signature exactly, minus the leading `client` parameter (which `_client()` provides).

   You should end up with **~19 new `@mcp.tool()` functions**:
   - `concept_schemes`: `list_concept_schemes`, `get_concept_scheme`, `create_concept_scheme`,
     `update_concept_scheme`
   - `data_structures`: `list_data_structures`, `get_data_structure`, `create_data_structure`,
     `update_data_structure`
   - `dataflows`: `list_dataflows`, `get_dataflow_structure`, `create_dataflow`
   - `representation_maps`: `list_representation_maps`, `get_representation_map`,
     `create_representation_map`, `update_representation_map`, `list_multi_representation_maps`,
     `get_multi_representation_map`, `create_multi_representation_map`,
     `update_multi_representation_map`
   - `structure_maps`: `list_structure_maps`, `get_structure_map`, `create_structure_map`,
     `update_structure_map`

   (If the module-level function count differs from this list because an earlier subtask's review
   changed something, wire up whatever actually exists — this list is a cross-check, not a rigid
   spec to force-fit.)

3. Update the `FastMCP(..., instructions=...)` string (currently describes only agencies/codelists)
   to also describe the mapping workflow and its recommended build order. Keep the tone and length
   consistent with the existing text — it's a short paragraph, not a tutorial. Mention:
   - The end-to-end build order: ConceptScheme -> Codelist -> DataStructureDefinition -> Dataflow ->
     RepresentationMap (or MultiRepresentationMap) -> StructureMap.
   - That `get_dataflow_structure` is the tool to call to discover a dataflow's component ids
     before building a mapping.
   - That `StructureMap` rules reference `RepresentationMap`s/`MultiRepresentationMap`s by id, so
     those should be created first.
   - That `dry_run=true` previews without mutating (this is already mentioned for the existing
     tools — just make sure the new tools are covered by the same blanket statement rather than
     repeating it awkwardly).

4. Do **not** change the `if __name__ == "__main__":` block or any existing tool.

## 2. `README.md` changes

Open [`../../README.md`](../../README.md). Add a new section (after whatever existing sections
describe agencies/codelists) titled something like "Mapping workflow" that:
- Lists the new artefact types supported (ConceptScheme, DataStructureDefinition, Dataflow,
  RepresentationMap/MultiRepresentationMap, StructureMap) in one line each.
- Shows the recommended build order (reuse the diagram/order from
  [`../00-shared-context.md`](../00-shared-context.md)'s "End-to-end build order" section).
- Briefly notes the "always reference by URN" convention so a reader understands why tool
  parameters often accept `{"agency": ..., "id": ..., "version": ...}` dicts.

Keep it concise — this is a reference section, not a tutorial. Match the existing README's
tone/structure (check its current length and level of detail before writing).

## Definition of done

- `server.py` imports all 5 new modules and exposes all of their public functions as `@mcp.tool()`s.
- `get_errors` on `server.py` is clean.
- `FastMCP(...)` instructions text updated.
- README has a new "Mapping workflow" section.
- Run the **full** test suite (`uv run pytest` from `sdmx-authoring-mcp/`, or use the test-running
  tool pointed at the whole `tests/` directory) and confirm everything passes or skips cleanly —
  this is the first point at which all subtasks' tests run together, so it's your chance to catch
  any cross-module id collisions between test files (e.g. two test files both using
  `TEST_CS_FOO` for a concept scheme id) — if you find any, rename to disambiguate.
