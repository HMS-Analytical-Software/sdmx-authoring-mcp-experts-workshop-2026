# Subtask 05 (dev): `representation_maps.py`

**Read [`../00-shared-context.md`](../00-shared-context.md) in full first.**

Depends on: subtask 01 (`FmrClient` representation-map methods) only. Can be done in parallel with
subtasks 02–04 since it only needs `Codelist`s (already supported by existing `codelists.py`) as
source/target, not concept schemes or DSDs.

## Objective

Create `representation_maps.py` with list/get/create/update for **both**:
1. `RepresentationMap` (single source codelist -> single target codelist, list of `ValueMap`s).
2. `MultiRepresentationMap` (multiple source codelists -> multiple target codelists in
   combination, list of `MultiValueMap`s) — needed later by subtask 06's `MultiComponentMap` rules.

These two are structurally parallel (same shape, scalar vs. list fields) — implement them as two
clearly-separated sets of functions in the same file, not one overloaded/polymorphic set.

## Required functions

```python
# --- RepresentationMap (single source/target) ---

def list_representation_maps(client: FmrClient, agency: str) -> list[dict]: ...

def get_representation_map(
    client: FmrClient, agency: str, representation_map_id: str, version: str = "+"
) -> dict: ...

def create_representation_map(
    client: FmrClient,
    agency: str,
    representation_map_id: str,
    version: str,
    name: str,
    description: str | None,
    source: dict | str,
    target: dict | str,
    value_maps: list[dict],
    dry_run: bool = False,
) -> dict: ...

def update_representation_map(
    client: FmrClient,
    agency: str,
    representation_map_id: str,
    version: str,
    add_value_maps: list[dict] | None = None,
    modify_value_maps: list[dict] | None = None,
    remove_value_maps: list[str] | None = None,  # list of source values to remove
    dry_run: bool = False,
) -> dict: ...

# --- MultiRepresentationMap (multiple sources/targets in combination) ---

def list_multi_representation_maps(client: FmrClient, agency: str) -> list[dict]: ...

def get_multi_representation_map(
    client: FmrClient, agency: str, representation_map_id: str, version: str = "+"
) -> dict: ...

def create_multi_representation_map(
    client: FmrClient,
    agency: str,
    representation_map_id: str,
    version: str,
    name: str,
    description: str | None,
    sources: list[dict | str],
    targets: list[dict | str],
    value_maps: list[dict],
    dry_run: bool = False,
) -> dict: ...

def update_multi_representation_map(
    client: FmrClient,
    agency: str,
    representation_map_id: str,
    version: str,
    add_value_maps: list[dict] | None = None,
    modify_value_maps: list[dict] | None = None,
    remove_value_maps: list[list[str]] | None = None,  # list of source-value tuples to remove
    dry_run: bool = False,
) -> dict: ...
```

### `source`/`target` resolution

Each of `source`, `target` (singular) or an entry in `sources`, `targets` (plural): if `str`, use
as-is (assumed to already be a URN); if `dict` `{"agency":..., "id":..., "version":...}`, resolve
via `urn.build_urn("Codelist", **value)`. Write one small private helper
`_resolve_ref(value: dict | str, sdmx_class: str = "Codelist") -> str` and reuse it everywhere.

### `value_maps` dict shape (singular variant)

```python
{"source": "US", "target": "USA", "valid_from": None, "valid_to": None}  # -> ValueMap
```
`valid_from`/`valid_to`, if given as strings, should be parsed to `datetime` with
`datetime.fromisoformat(...)`; if omitted, pass `None`.

### `value_maps` dict shape (multi variant)

```python
{"source": ["DE", "LC"], "target": ["EUR"], "valid_from": None, "valid_to": None}  # -> MultiValueMap
```

### Behaviour (singular)

- `create_representation_map`: probe via `client.get_representation_map(...)`; if found,
  `ValueError`. Build `RepresentationMap(id=..., agency=..., version=..., name=..., description=...,
  source=_resolve_ref(source), target=_resolve_ref(target),
  maps=[ValueMap(source=vm["source"], target=vm["target"], valid_from=..., valid_to=...) for vm in value_maps])`.
  Submit.
- `update_representation_map`: fetch current (raise `ValueError` if `NotFound`). `ValueMap` has no
  own id — its natural key is `.source`. Validate: `add_value_maps` sources must not already be
  mapped; `modify_value_maps`/`remove_value_maps` sources must already be mapped. Merge: start from
  current `.maps`, drop any whose `.source` is in `remove_value_maps`, replace any whose `.source`
  matches an entry in `modify_value_maps` (full replace of that `ValueMap`), append all of
  `add_value_maps`. Rebuild `RepresentationMap` with same id/agency/version/source/target, submit.

### Behaviour (multi) — same shape, adapted for list-valued source/target

- `create_multi_representation_map`: same pattern, but `source=[_resolve_ref(s) for s in sources]`,
  `target=[_resolve_ref(t) for t in targets]`, `maps=[MultiValueMap(source=vm["source"],
  target=vm["target"], ...) for vm in value_maps]`.
- `update_multi_representation_map`: same merge pattern, but the natural key for a `MultiValueMap`
  is the tuple `tuple(.source)` (since `.source` is itself a list) — match `remove_value_maps`
  entries (each a `list[str]`) against `tuple(mv.source)`.

### Serialization

`_value_map_to_dict`/`_multi_value_map_to_dict` and
`_representation_map_to_dict`/`_multi_representation_map_to_dict` — straightforward field
extraction, `valid_from`/`valid_to` serialized back to ISO strings (`.isoformat()`) if not `None`.

### `_submit_result`

Same small helper, copied into this file.

## Tests — `tests/test_representation_maps.py`

Self-contained: create 2 throwaway `Codelist`s via `codelists.create_codelist` directly (e.g.
`TEST_RM_SRC_CL` with codes `US`/`DE`, `TEST_RM_TGT_CL` with codes `USA`/`DEU`). Cover, for **both**
the singular and multi variants:
- Create, duplicate-create raises `ValueError`.
- `get_*` round-trips.
- `update_*`: add (new source succeeds, duplicate source raises), modify (existing source succeeds,
  missing source raises), remove (existing source succeeds, missing source raises).
- `dry_run=True` doesn't mutate.

Use test-scoped/prefixed ids.

## Definition of done

Files created, `get_errors` clean, tests pass or skip cleanly, `server.py` untouched.
