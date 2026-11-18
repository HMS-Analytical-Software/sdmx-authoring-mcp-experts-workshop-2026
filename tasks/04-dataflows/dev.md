# Subtask 04 (dev): `dataflows.py`

**Read [`../00-shared-context.md`](../00-shared-context.md) in full first.**

Depends on: subtask 01 (`FmrClient` dataflow methods) and subtask 03 (a DSD must be creatable for
`create_dataflow` to have something to reference).

## Objective

Create `dataflows.py` with read tools (list dataflows, inspect a dataflow's structure/components —
this is what lets an agent discover valid component ids before building `ComponentMap`s later) plus
one create tool. No update tool is needed for this subtask — dataflows are simple enough that
re-creating under a new version is the expected path if something needs to change (don't add
`update_dataflow`, it's out of scope).

## Required functions

```python
def list_dataflows(client: FmrClient, agency: str) -> list[dict]: ...

def get_dataflow_structure(
    client: FmrClient, agency: str, dataflow_id: str, version: str = "~"
) -> dict: ...

def create_dataflow(
    client: FmrClient,
    agency: str,
    dataflow_id: str,
    version: str,
    name: str,
    description: str | None,
    data_structure: dict | str,
    dry_run: bool = False,
) -> dict: ...
```

### `list_dataflows`

Calls `client.get_dataflows(agency)` (defaults `id="*"`, `version="~"` from the `FmrClient` method
signature — just pass `agency`). Convert each `Dataflow` to
`{"id": df.id, "agency": df.agency, "version": df.version, "name": df.name,
"description": df.description}`.

### `get_dataflow_structure`

Calls `client.get_dataflow_structure(agency, dataflow_id, version)` which returns a `DataflowInfo`.
Convert to:
```python
{
    "id": info.id,
    "agency": str(info.agency),  # DataflowInfo.agency may be an Agency object; stringify its .id if so — check the actual type at runtime
    "version": info.version,
    "name": info.name,
    "description": info.description,
    "components": [
        {
            "id": c.id,
            "role": {"D": "dimension", "A": "attribute", "M": "measure"}[c.role.value if hasattr(c.role, "value") else c.role],
            "required": c.required,
            "data_type": c.dtype.value if c.dtype else None,
            "codelist": c.enum_ref,  # URN string, or None
        }
        for c in info.components
    ],
}
```
Catch `pysdmx.errors.NotFound` and re-raise as `ValueError`
(`f"Dataflow '{agency}:{dataflow_id}({version})' not found."`).

Note: `Component.role` is a `Role` enum (`Role.DIMENSION` etc., whose `.value` is `"D"`/`"A"`/`"M"`)
— check this matches at runtime (it may already compare equal to the plain string in some pysdmx
versions, but prefer being explicit and correct over assuming).

### `create_dataflow`

- `data_structure`: resolve to a URN string — if given as a `str`, use as-is; if given as a dict
  `{"agency": ..., "id": ..., "version": ...}`, resolve with
  `urn.build_urn("DataStructure", **data_structure)`.
- Probe via `client.get_dataflow_structure(agency, dataflow_id, version)` or a plain
  `client.get_dataflows(agency, dataflow_id, version)` lookup to check for an existing dataflow
  with this id+version — whichever is simpler and reliable; if the probe raises `NotFound`, proceed
  to create; if it succeeds (found), raise `ValueError` ("already exists").
  (Hint: `client.get_dataflows(agency, dataflow_id, version)` returning a non-empty list is
  probably the cleaner existence check than `get_dataflow_structure`, since the latter does extra
  schema-resolution work you don't need here.)
- Build `Dataflow(id=dataflow_id, agency=agency, version=version, name=name,
  description=description, structure=<urn string>)` and
  `return _submit_result(client.submit(dataflow, dry_run=dry_run))`.

### `_submit_result`

Same small helper, copied into this file.

## Tests — `tests/test_dataflows.py`

Self-contained: build (or reuse within the test) a `ConceptScheme` + `Codelist` + `DataStructureDefinition`
fixture (call `concept_schemes.create_concept_scheme`, `codelists.create_codelist`,
`data_structures.create_data_structure` directly), then:
- `create_dataflow` referencing that DSD succeeds; re-creating the same id+version raises
  `ValueError`.
- `list_dataflows` includes the created dataflow.
- `get_dataflow_structure` on it returns the expected components (matching what the DSD was built
  with — same ids/roles).
- `dry_run=True` doesn't mutate.

Use test-scoped/prefixed ids.

## Definition of done

Same as prior subtasks: files created, `get_errors` clean, tests pass or skip cleanly, `server.py`
untouched.
