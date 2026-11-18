# Subtask 02 (dev): `concept_schemes.py`

**Read [`../00-shared-context.md`](../00-shared-context.md) in full first.**

Depends on: subtask 01 (`urn.py`, `FmrClient.get_concept_scheme`/`list_concept_schemes` must exist).

## Objective

Create `concept_schemes.py`, a new sibling module exposing list/get/create/update functions for
`ConceptScheme` + `Concept`, following **exactly** the same shape as [`../../codelists.py`](../../codelists.py)
(open it side-by-side while you write this — `Concept` plays the role `Code` plays there, and
`ConceptScheme` plays the role `Codelist` plays there).

## Required functions

```python
def list_concept_schemes(client: FmrClient, agency: str) -> list[dict]: ...

def get_concept_scheme(
    client: FmrClient, agency: str, concept_scheme_id: str, version: str = "+"
) -> dict: ...

def create_concept_scheme(
    client: FmrClient,
    agency: str,
    concept_scheme_id: str,
    version: str,
    name: str,
    description: str | None = None,
    concepts: list[dict] | None = None,
    dry_run: bool = False,
) -> dict: ...

def update_concept_scheme(
    client: FmrClient,
    agency: str,
    concept_scheme_id: str,
    version: str,
    add_concepts: list[dict] | None = None,
    modify_concepts: list[dict] | None = None,
    dry_run: bool = False,
) -> dict: ...
```

### Concept dict shape (input, for `concepts`/`add_concepts`/`modify_concepts`)

```python
{
    "id": "FREQ",                 # required
    "name": "Frequency",          # required for create/add; optional for modify (keep existing if absent)
    "description": "...",         # optional
    "data_type": "String",        # optional — maps to pysdmx DataType, e.g. DataType("String"); see note below
    "codelist": {"agency": "BIS", "id": "CL_FREQ", "version": "1.0"},  # optional — a codelist this concept's values come from
}
```

- `data_type`, if given, should be converted with `DataType(value)` (import `DataType` from
  `pysdmx.model`) and passed as the `Concept.dtype` field. If the value doesn't match a valid
  `DataType` member, let the resulting `ValueError`/`Invalid` surface (don't swallow it) — or
  catch it and re-raise as a `ValueError` with a clearer message naming the valid options; your
  choice, but be consistent.
- `codelist`, if given, must be resolved with `urn.build_urn("Codelist", agency, id, version)` and
  passed as `Concept.enum_ref` (a URN string) — **never** fetch and embed the actual `Codelist`
  object (see shared-context convention #6).
- Do not implement `facets` support in this subtask — leave it out of the dict shape entirely (not
  needed for the mapping workflow; keep scope tight).

### Serialization helpers (private, `_`-prefixed)

```python
def _concept_to_dict(concept: Concept) -> dict:
    return {
        "id": concept.id,
        "name": concept.name,
        "description": concept.description,
        "data_type": concept.dtype.value if concept.dtype else None,
        "codelist": concept.enum_ref,
    }

def _concept_scheme_to_dict(scheme: ConceptScheme) -> dict:
    return {
        "id": scheme.id,
        "agency": scheme.agency,
        "version": scheme.version,
        "name": scheme.name,
        "description": scheme.description,
        "concepts": [_concept_to_dict(c) for c in scheme.concepts],
    }
```//
(Check whether `concept.dtype` is already a plain string or a `DataType` enum member in the
installed pysdmx version — `DataType` is a `str, Enum` subclass so `.value` should work either way,
but double check with a quick read of `pysdmx.model.__base.DataType`.)

### Behaviour

- `list_concept_schemes`: wraps `client.list_concept_schemes(agency)`, converts each to dict.
- `get_concept_scheme`: wraps `client.get_concept_scheme(...)`, converts to dict; catches
  `pysdmx.errors.NotFound` and re-raises as `ValueError`
  (`f"ConceptScheme '{agency}:{concept_scheme_id}({version})' not found."`).
- `create_concept_scheme`: probe via `client.get_concept_scheme(...)` — if it does **not** raise
  `NotFound`, raise `ValueError` ("... already exists; use update_concept_scheme instead.").
  Otherwise build `ConceptScheme(id=..., agency=..., version=..., name=..., description=...,
  items=[Concept(...) for each concept dict])` and `return _submit_result(client.submit(scheme, dry_run=dry_run))`.
- `update_concept_scheme`: fetch current scheme (raise `ValueError` if `NotFound`, pointing at
  `create_concept_scheme`). Validate: every `add_concepts` id must be new, every `modify_concepts`
  id must already exist (same validation style as `update_codelist` — copy its exact error-message
  wording pattern, just s/code/concept/ and s/codelist/concept scheme/). Build the merged concept
  list (existing concepts, with any in `modify_concepts` overlaid field-by-field keeping
  unspecified fields as-is, then append all of `add_concepts`), rebuild a `ConceptScheme` with the
  same id/agency/version, submit.

### `_submit_result` helper

Copy the exact 6-line `_submit_result(result: SubmissionResult) -> dict` function from
`codelists.py` into this file too (it's small and duplicated per-module in the existing code, so
keep following that pattern rather than introducing a shared import).

## Tests — `tests/test_concept_schemes.py`

Mirror `tests/test_codelists.py`'s structure and style exactly. Use the `fmr_client` fixture from
`conftest.py`. Cover, in one or more test functions:
- Create a concept scheme with 2 concepts (one plain, one with a `data_type`), then creating the
  same id+version again raises `ValueError`.
- `get_concept_scheme` returns the expected shape.
- `update_concept_scheme` with `add_concepts` (new id succeeds; re-adding an existing id raises
  `ValueError`) and `modify_concepts` (existing id succeeds; non-existent id raises `ValueError`).
- `dry_run=True` on both create and update does **not** mutate the registry (verify by re-fetching
  afterwards and asserting nothing changed, same pattern as
  `test_create_agency_dry_run_does_not_mutate_registry`).

Use unique, randomly-suffixed or clearly test-scoped ids (e.g. prefix `TEST_CS_`) so repeated test
runs against a shared lab FMR don't collide — check how `test_codelists.py` handles this (it may
rely on fixed ids and assume a clean FMR between runs; follow whatever that file actually does).

## Definition of done

- `concept_schemes.py` created with the 4 public functions + 2 private helpers + `_submit_result`,
  matching the style/conventions of `codelists.py`.
- `tests/test_concept_schemes.py` created and passing against a live FMR (or skipping cleanly if
  FMR is unreachable).
- `get_errors` clean on both files.
- Do **not** touch `server.py` in this subtask (that's subtask 07).
