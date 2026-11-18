# Shared context — read this before any subtask

This folder contains subtasks that together extend `sdmx-authoring-mcp` (an MCP server exposing
SDMX authoring tools backed by a Fusion Metadata Registry, "FMR") so it can author a **complete,
no-assumptions SDMX mapping workflow**: create a `ConceptScheme`, a `Codelist` (already exists),
a `DataStructureDefinition` (DSD), a `Dataflow`, a `RepresentationMap`, and finally a `StructureMap`
(with `ComponentMap`/`MultiComponentMap`/`FixedValueMap`/`ImplicitComponentMap`/`DatePatternMap`
rules) that links a source dataflow to a target dataflow.

Each subtask folder has a `dev.md` (instructions for the agent implementing it) and a `review.md`
(instructions for a **different** agent reviewing the implementation). Do the subtasks in order —
each one's `dev.md` states its dependencies.

## Repository layout (flat sibling modules, no subpackages)

```
sdmx-authoring-mcp/
  server.py          # FastMCP app; @mcp.tool() wrappers only, no logic
  config.py          # pydantic-settings Settings (env-driven)
  fmr_client.py       # FmrClient: reads via pysdmx RegistryClient, writes via write_sdmx()+POST
  agencies.py         # existing: agency CRUD — READ THIS FIRST as the reference pattern
  codelists.py        # existing: codelist CRUD — READ THIS FIRST as the reference pattern
  urn.py              # NEW (subtask 01): build_urn() helper
  concept_schemes.py  # NEW (subtask 02)
  data_structures.py  # NEW (subtask 03)
  dataflows.py        # NEW (subtask 04)
  representation_maps.py  # NEW (subtask 05)
  structure_maps.py  # NEW (subtask 06)
  tests/
    conftest.py       # fmr_client fixture: skips tests if FMR unreachable
    test_agencies.py  # existing pattern to mirror
    test_codelists.py # existing pattern to mirror
```

**Before writing any code**, open and read in full:
- [`agencies.py`](../agencies.py)
- [`codelists.py`](../codelists.py)
- [`fmr_client.py`](../fmr_client.py)
- [`server.py`](../server.py)
- [`tests/conftest.py`](../tests/conftest.py) and [`tests/test_codelists.py`](../tests/test_codelists.py)

These are the **reference implementations**. Every new module must follow the exact same
conventions — do not invent a different style.

## Conventions every subtask MUST follow

1. **Module shape**: plain functions `(client: FmrClient, ...) -> dict | list[dict]`. No classes.
   `server.py` is the *only* place that imports `mcp` / uses `@mcp.tool()`.
2. **Errors**: raise `ValueError` with a clear, specific message for any validation failure
   (duplicate create, missing update target, invalid cross-field combination, etc.). Catch
   `pysdmx.errors.NotFound` from `FmrClient` calls and re-raise as `ValueError`.
3. **Create semantics**: `create_*` must probe for an existing id(+version) first and raise
   `ValueError` ("... already exists; use update_* to modify it.") if found — never silently
   overwrite.
4. **Update semantics**: `update_*` does an in-place fetch → merge in Python → resubmit under the
   **same** id+version (no automatic version bump). Validate every add/modify/remove operation
   before building the merged object (e.g. adding an id that already exists is a `ValueError`;
   modifying/removing an id that doesn't exist is a `ValueError`).
5. **`dry_run`**: every mutating tool takes `dry_run: bool = False` as its last parameter and
   returns `FmrClient.submit(artefact, dry_run=dry_run)` passed through the shared
   `_submit_result(result) -> dict` helper (copy the one from `codelists.py` into each new module,
   or factor it into `fmr_client.py` if you prefer — check with existing modules for the exact
   shape: `{"success", "dry_run", "status_code", "message"}`).
6. **Never embed, always reference by URN.** When one artefact needs to point at another
   maintainable artefact (e.g. a `ComponentMap` pointing at a `RepresentationMap`, a `Dataflow`
   pointing at a `DataStructureDefinition`, a `Concept` pointing at a `Codelist`), build a URN
   string reference with `urn.build_urn(sdmx_class, agency, id_, version)` — **never** embed the
   full nested pysdmx object. Every parameter in the new tools that accepts such a reference should
   accept **either** a raw URN `str` **or** an `{"agency": ..., "id": ..., "version": ...}` dict,
   and resolve the dict form via `build_urn`.
7. **Docstrings/comments**: one short line stating what isn't obvious from the code. No
   multi-paragraph explanations, no restating what the next line does.
8. **Tests**: integration tests against a live FMR, using the `fmr_client` fixture from
   `tests/conftest.py` (skips cleanly if FMR is unreachable). Drive the module functions directly —
   do **not** go through `server.py` / the MCP transport. Each test file should be self-contained:
   build whatever fixture artefacts it needs (e.g. a throwaway `ConceptScheme` + `Codelist`) rather
   than assuming anything already exists in the registry.

## pysdmx reference (already an installed dependency — `pysdmx[xml]`)

Import everything from `pysdmx.model` (not submodules) to match existing code style, e.g.
`from pysdmx.model import Concept, ConceptScheme`.

Key classes you'll use across these subtasks (exact fields — verified against pysdmx source):

- `Concept` (`pysdmx.model.concept`): `id`, `name`, `description`, `dtype` (`DataType` enum,
  e.g. `DataType.STRING`), `facets` (`Facets` instance, optional), `codes` (`Codelist`, optional —
  **don't use this**, use `enum_ref` instead per convention #6), `enum_ref` (`str`, optional URN).
- `ConceptScheme` (`pysdmx.model.concept`, subclass of `ItemScheme`): `id`, `agency`, `name`,
  `description`, `version`, `items: Sequence[Concept]` (also exposed as `.concepts`).
- `Component` (`pysdmx.model.dataflow`): `id`, `required: bool`, `role` (`Role` enum: `Role.DIMENSION`
  `"D"`, `Role.MEASURE` `"M"`, `Role.ATTRIBUTE` `"A"`), `concept: Concept | ItemReference` (use
  `ItemReference` per convention #6), `local_dtype`, `local_facets`, `name`, `description`,
  `local_codes` (don't use, use `local_enum_ref` instead), `attachment_level: str` — **mandatory
  when `role == Role.ATTRIBUTE`, forbidden otherwise** (pysdmx raises `Invalid` if you get this
  wrong — validate it yourself first and raise a clear `ValueError`), `local_enum_ref: str | None`.
- `Components` (`pysdmx.model.dataflow`, `UserList[Component]`): construct with
  `Components([component1, component2, ...])`. Raises if there are duplicate component ids.
  Properties: `.dimensions`, `.attributes`, `.measures` (filtered by role).
- `Group` (`pysdmx.model.dataflow`): `id`, `dimensions: Sequence[str]`.
- `DataStructureDefinition` (`pysdmx.model.dataflow`, `MaintainableArtefact`, **`kw_only=True`**):
  `id`, `agency`, `name`, `description`, `version`, `components: Components`,
  `groups: Sequence[Group] | None`.
- `Dataflow` (`pysdmx.model.dataflow`, `MaintainableArtefact`): `id`, `agency`, `name`,
  `description`, `version`, `structure: DataStructureDefinition | str` — **always pass a URN
  string** here (e.g. `"DataStructure=MY_AGENCY:MY_DSD(1.0)"`), never a `DataStructureDefinition`
  instance, per convention #6.
- `ItemReference` (`pysdmx.model.__base`, re-exported from `pysdmx.model`): coordinates of an item
  living inside a maintained item scheme. Constructor fields include `sdmx_type`, `agency`, `id`,
  `version` (these name the *scheme*), plus the item's own id. **Before using this in subtask 03,
  inspect `pysdmx.model.__base.ItemReference`'s exact field names in your environment** (e.g. via
  `python -c "import pysdmx.model as m; help(m.ItemReference)"` or reading the installed package
  source) since the exact kwarg for "the concept's own id within the scheme" needs confirming.
- `ValueMap` (`pysdmx.model.map`): `source: str`, `target: str`, `valid_from`/`valid_to` (optional
  `datetime`).
- `RepresentationMap` (`pysdmx.model.map`, `MaintainableArtefact`): `id`, `agency`, `name`,
  `description`, `version`, `source: str` (URN), `target: str` (URN), `maps: Sequence[ValueMap]`.
- `MultiValueMap` (`pysdmx.model.map`): `source: Sequence[str]`, `target: Sequence[str]`,
  `valid_from`/`valid_to` (optional).
- `MultiRepresentationMap` (`pysdmx.model.map`, `MaintainableArtefact`): same shape as
  `RepresentationMap` but `source`/`target` are `Sequence[str]` and `maps: Sequence[MultiValueMap]`.
- `ComponentMap` (`pysdmx.model.map`): `source: str`, `target: str`,
  `values: RepresentationMap | str` — **always pass the URN `str`** of an existing
  `RepresentationMap`, per convention #6.
- `MultiComponentMap` (`pysdmx.model.map`): `source: Sequence[str]`, `target: Sequence[str]`,
  `values: MultiRepresentationMap | str` — URN `str` of an existing `MultiRepresentationMap`.
- `FixedValueMap` (`pysdmx.model.map`): `target: str`, `value: Any`,
  `located_in: "source" | "target" = "target"`.
- `ImplicitComponentMap` (`pysdmx.model.map`): `source: str`, `target: str`.
- `DatePatternMap` (`pysdmx.model.map`): `source: str`, `target: str`, `pattern: str`,
  `frequency: str`, `id` (optional), `locale: str = "en"`,
  `pattern_type: "fixed" | "variable" = "fixed"`,
  `resolve_period: "startOfPeriod" | "endOfPeriod" | "midPeriod" | None`.
- `StructureMap` (`pysdmx.model.map`, `MaintainableArtefact`): `id`, `agency`, `name`, `description`,
  `version`, `source: str` (URN of source DSD or Dataflow), `target: str` (URN of target),
  `maps: Sequence[ComponentMap | DatePatternMap | FixedValueMap | ImplicitComponentMap |
  MultiComponentMap]`. Supports `sm["COMPONENT_ID"]` lookup and iteration.

**`FmrClient.submit()`** (already implemented, do not change its signature) serialises whatever
pysdmx object(s) you pass it with `write_sdmx(..., sdmx_format=Format.STRUCTURE_SDMX_ML_3_0)` and
POSTs to FMR — it already supports every type listed above.

## `RegistryClient` read methods you'll wrap in `fmr_client.py` (subtask 01)

All on `self._registry` (a `pysdmx.api.fmr.RegistryClient`):
- `get_concepts(agency, id, version="~") -> ConceptScheme` (id required, **no wildcard**).
- `get_data_structures(agency="*", id="*", version="~") -> Sequence[DataStructureDefinition]`
  (wildcard **is** supported natively).
- `get_dataflows(agency="*", id="*", version="~") -> Sequence[Dataflow]` (wildcard supported).
- `get_dataflow_details(agency, id, version="~", detail=...) -> DataflowInfo` — pass
  `detail="schema"` to get `.components` populated.
- `get_mapping(agency, id, version="~") -> StructureMap` (id required, **no wildcard**).
- `get_code_map(agency, id, version="~") -> RepresentationMap | MultiRepresentationMap` (id
  required, **no wildcard**).

For the three "id required, no wildcard" cases (`get_concepts`, `get_mapping`, `get_code_map`),
`list_*` must use the same **direct REST workaround already used by `FmrClient.list_codelists()`**:
`GET {fmr_sdmx_url}/structure/{type}/{agency}/all/all` with
`Accept: application/vnd.sdmx.structure+xml;version=3.0.0`, then `read_sdmx()` the response body
and filter `message.structures` by `isinstance(s, <Type>)`. The REST type path segments are:
`conceptscheme`, `structuremap`, `representationmap`.

## End-to-end build order (for your mental model, and for integration testing in later subtasks)

```
ConceptScheme ──┐
                ├──> DataStructureDefinition ──> Dataflow ──┐
Codelist ───────┘                                           ├──> StructureMap
                                              RepresentationMap ──┘
```
