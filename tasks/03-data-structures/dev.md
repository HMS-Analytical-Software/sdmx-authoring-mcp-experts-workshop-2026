# Subtask 03 (dev): `data_structures.py`

**Read [`../00-shared-context.md`](../00-shared-context.md) in full first.**

Depends on: subtask 01 (`FmrClient` DSD methods) and subtask 02 (concept schemes must exist so DSDs
can reference concepts).

## Objective

Create `data_structures.py` exposing list/get/create/update for `DataStructureDefinition` — the
most involved artefact in this whole effort because each `Component` references a `Concept` (via
`ItemReference`) and optionally a `Codelist` (via URN), and attributes carry extra validation
(`attachment_level`).

## Step 0 — confirm `ItemReference`'s exact fields

Before writing `_dict_to_component`, run this (or read the installed source directly) to confirm
the constructor kwargs:

```bash
python3 -c "from pysdmx.model import ItemReference; help(ItemReference)"
```

You're looking for: the field that names the *scheme* type (likely `sdmx_type="Concept"`), the
fields for the scheme's own coordinates (`agency`, `id`, `version`), and the field for the specific
concept's id *within* that scheme (commonly `item_id`, but confirm — it might be a different name
in the installed version). Use whatever you find; don't guess blindly.

## Required functions

```python
def list_data_structures(client: FmrClient, agency: str) -> list[dict]: ...

def get_data_structure(
    client: FmrClient, agency: str, data_structure_id: str, version: str = "+"
) -> dict: ...

def create_data_structure(
    client: FmrClient,
    agency: str,
    data_structure_id: str,
    version: str,
    name: str,
    description: str | None,
    components: list[dict],
    groups: list[dict] | None = None,
    dry_run: bool = False,
) -> dict: ...

def update_data_structure(
    client: FmrClient,
    agency: str,
    data_structure_id: str,
    version: str,
    add_components: list[dict] | None = None,
    modify_components: list[dict] | None = None,
    remove_component_ids: list[str] | None = None,
    dry_run: bool = False,
) -> dict: ...
```

### Component dict shape (input)

```python
{
    "id": "FREQ",
    "role": "dimension",       # one of "dimension" | "attribute" | "measure"
    "required": True,
    "concept_scheme": {"agency": "BIS", "id": "BIS_CONCEPTS", "version": "1.0"},
    "concept_id": "FREQ",      # the id of the Concept within that scheme
    "data_type": "String",     # optional
    "codelist": {"agency": "BIS", "id": "CL_FREQ", "version": "1.0"},  # optional
    "attachment_level": "O",   # REQUIRED if role == "attribute", FORBIDDEN otherwise
}
```

### Validation you must implement yourself, before calling into pysdmx

- `role` must be one of `"dimension" | "attribute" | "measure"` (map to `Role.DIMENSION` /
  `Role.ATTRIBUTE` / `Role.MEASURE`). Anything else -> `ValueError` naming the valid options.
- If `role == "attribute"`: `attachment_level` **must** be present, else `ValueError` explaining
  it's required for attributes (don't let this fall through to pysdmx's own `Invalid` exception —
  catch it earlier with a clearer message; mirror pysdmx's own validation but surface it as a
  `ValueError` consistent with convention #2).
- If `role != "attribute"`: `attachment_level` **must not** be given (same reasoning, other
  direction).
- `components` (for create) must be a non-empty list, and must not contain duplicate `id`s —
  raise `ValueError` yourself with a clear message before even constructing `Components(...)` (which
  would otherwise raise a less friendly `pysdmx.errors.Invalid`).

### Building a `Component`

```python
from pysdmx.model import Component, ItemReference, Role, DataType

concept_ref = ItemReference(
    sdmx_type="Concept",
    agency=d["concept_scheme"]["agency"],
    id=d["concept_scheme"]["id"],
    version=d["concept_scheme"]["version"],
    item_id=d["concept_id"],  # <-- confirm this kwarg name per Step 0 above
)
component = Component(
    id=d["id"],
    required=d["required"],
    role=_ROLE_MAP[d["role"]],  # {"dimension": Role.DIMENSION, "attribute": Role.ATTRIBUTE, "measure": Role.MEASURE}
    concept=concept_ref,
    local_dtype=DataType(d["data_type"]) if d.get("data_type") else None,
    local_enum_ref=build_urn("Codelist", **d["codelist"]) if d.get("codelist") else None,
    attachment_level=d.get("attachment_level"),
)
```

### Building a `Group`

```python
from pysdmx.model import Group
Group(id=g["id"], dimensions=g["dimensions"])
```

### Serialization (dict output)

`_component_to_dict(c: Component) -> dict` — inverse of the above: extract `id`, `role` (map back
to `"dimension"|"attribute"|"measure"` string), `required`, `concept_scheme` + `concept_id` from
`c.concept` (handle both the `ItemReference` case and, defensively, the case where pysdmx resolved
it to a full `Concept` object when reading back from FMR — in that case derive `concept_scheme`
from whatever scheme-identifying fields are available on the returned object, and `concept_id` from
`c.concept.id`), `data_type` from `c.local_dtype.value` if set, `codelist` from `c.local_enum_ref`
(leave as the raw URN string — don't bother parsing it back into an `{agency,id,version}` dict),
`attachment_level`.

`_dsd_to_dict(dsd: DataStructureDefinition) -> dict` — `id`, `agency`, `version`, `name`,
`description`, `components: [_component_to_dict(c) for c in dsd.components]`,
`groups: [{"id": g.id, "dimensions": list(g.dimensions)} for g in (dsd.groups or [])]`.

### Behaviour

- `create_data_structure`: probe via `client.get_data_structure(...)`; if found, `ValueError`
  ("already exists; use update_data_structure"). Validate+build all components (and groups if
  given), construct `Components([...])`, construct `DataStructureDefinition(id=..., agency=...,
  version=..., name=..., description=..., components=..., groups=...)`, submit.
- `update_data_structure`: fetch current (raise `ValueError` if `NotFound`). Validate
  `add_components` ids are new, `modify_components`/`remove_component_ids` ids exist. Merge:
  start from current components, apply removes, apply modifies (full replace of that component —
  simpler and less error-prone than partial field merging for a type this nested), append adds.
  Rebuild `Components([...])`, rebuild `DataStructureDefinition` with same id/agency/version,
  submit.

### `_submit_result`

Same pattern as subtask 02 — copy the small helper into this file too.

## Tests — `tests/test_data_structures.py`

Self-contained: in the test's own setup, create (or reuse within the same test) a `ConceptScheme`
with at least 2 concepts and a `Codelist` with at least 2 codes (via `concept_schemes.py` and
`codelists.py` directly — these are plain functions, call them like any other helper), then build a
DSD with at least: 1 dimension (referencing a concept, with a codelist enumeration), 1 measure, and
1 attribute (exercising `attachment_level`). Cover:
- Create, then duplicate-create raises `ValueError`.
- An attribute component **without** `attachment_level` raises `ValueError` at the
  `create_data_structure` call (don't let it reach pysdmx's own error).
- A non-attribute component **with** `attachment_level` raises `ValueError`.
- `get_data_structure` round-trips the expected shape.
- `update_data_structure`: add a new component, modify an existing one, remove one; each
  wrong-usage case (add existing id, modify/remove missing id) raises `ValueError`.
- `dry_run=True` on create and update doesn't mutate.

Use test-scoped/prefixed ids throughout (e.g. `TEST_DSD_...`, `TEST_CS_...`, `TEST_CL_...`) so this
test file doesn't collide with `test_concept_schemes.py`'s or `test_codelists.py`'s fixtures.

## Definition of done

Same as subtask 02's: both files created, `get_errors` clean, tests pass or skip cleanly. Don't
touch `server.py`.
