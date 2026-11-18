# Subtask 06 (dev): `structure_maps.py`

**Read [`../00-shared-context.md`](../00-shared-context.md) in full first.**

Depends on: subtask 04 (dataflows exist to reference) and subtask 05 (representation maps, both
singular and multi variants, exist to be referenced by component-map rules).

## Objective

Create `structure_maps.py` exposing list/get/create/update for `StructureMap`, the top-level
mapping artefact that links a source structure (DSD or Dataflow) to a target structure via a list
of heterogeneous mapping rules: `ComponentMap`, `MultiComponentMap`, `FixedValueMap`,
`ImplicitComponentMap`, `DatePatternMap`. **All five rule types are in scope — `MultiComponentMap`
is not optional or lower-priority, implement it with the same care as the others.**

## Required functions

```python
def list_structure_maps(client: FmrClient, agency: str) -> list[dict]: ...

def get_structure_map(
    client: FmrClient, agency: str, structure_map_id: str, version: str = "+"
) -> dict: ...

def create_structure_map(
    client: FmrClient,
    agency: str,
    structure_map_id: str,
    version: str,
    name: str,
    description: str | None,
    source_structure: dict | str,
    target_structure: dict | str,
    maps: list[dict],
    dry_run: bool = False,
) -> dict: ...

def update_structure_map(
    client: FmrClient,
    agency: str,
    structure_map_id: str,
    version: str,
    add_maps: list[dict] | None = None,
    modify_maps: list[dict] | None = None,
    remove_map_targets: list[str] | None = None,
    dry_run: bool = False,
) -> dict: ...
```

### `source_structure`/`target_structure` resolution

Each is `str` (URN, used as-is) or `dict`: `{"type": "dataflow" | "datastructure", "agency": ...,
"id": ..., "version": ...}`. Resolve via
`urn.build_urn("Dataflow" if value["type"] == "dataflow" else "DataStructure", value["agency"], value["id"], value["version"])`.
Write a small private `_resolve_structure_ref(value: dict | str) -> str` helper.

### Rule dict shape — one `"type"` field discriminates the rest

```python
# type == "component"
{"type": "component", "source": "REF_AREA", "target": "COUNTRY",
 "representation_map": {"agency": "BIS", "id": "RM_AREA", "version": "1.0"}}  # or a URN str

# type == "multi_component"
{"type": "multi_component", "source": ["COUNTRY", "CURRENCY"], "target": ["CURRENCY"],
 "representation_map": {"agency": "BIS", "id": "MRM_CURRENCY", "version": "1.0"}}  # or a URN str
 # NOTE: this must reference a MultiRepresentationMap (from subtask 05's multi variant),
 # not a plain RepresentationMap.

# type == "fixed_value"
{"type": "fixed_value", "target": "CONF_STATUS", "value": "F", "located_in": "target"}
# "located_in" optional, defaults to "target"

# type == "implicit"
{"type": "implicit", "source": "OBS_CONF", "target": "CONF_STATUS"}

# type == "date_pattern"
{"type": "date_pattern", "source": "DATE", "target": "TIME_PERIOD", "pattern": "MMM yy",
 "frequency": "M", "locale": "en", "pattern_type": "fixed", "resolve_period": None}
# "locale"/"pattern_type"/"resolve_period" optional, defaults shown above
```

### `_dict_to_map_rule(d: dict)` — builder, dispatches on `d["type"]`

```python
from pysdmx.model import (
    ComponentMap, MultiComponentMap, FixedValueMap, ImplicitComponentMap, DatePatternMap,
)
from urn import build_urn

def _resolve_representation_map_ref(value: dict | str) -> str:
    if isinstance(value, str):
        return value
    return build_urn("RepresentationMap", value["agency"], value["id"], value["version"])

def _dict_to_map_rule(d: dict):
    t = d["type"]
    if t == "component":
        return ComponentMap(
            source=d["source"], target=d["target"],
            values=_resolve_representation_map_ref(d["representation_map"]),
        )
    if t == "multi_component":
        return MultiComponentMap(
            source=list(d["source"]), target=list(d["target"]),
            values=_resolve_representation_map_ref(d["representation_map"]),
        )
    if t == "fixed_value":
        return FixedValueMap(
            target=d["target"], value=d["value"], located_in=d.get("located_in", "target"),
        )
    if t == "implicit":
        return ImplicitComponentMap(source=d["source"], target=d["target"])
    if t == "date_pattern":
        return DatePatternMap(
            source=d["source"], target=d["target"], pattern=d["pattern"],
            frequency=d["frequency"], locale=d.get("locale", "en"),
            pattern_type=d.get("pattern_type", "fixed"),
            resolve_period=d.get("resolve_period"),
        )
    raise ValueError(f"Unknown map rule type: {t!r}")
```
(`build_urn("RepresentationMap", ...)` is used for both the singular and multi representation-map
case — both artefact kinds share the same SDMX class name/URN shape; only the Python type returned
when *reading* them back differs, which is handled on the FmrClient side from subtask 01.)

### `_map_rule_to_dict(rule) -> dict` — inverse, type-switch on `isinstance`

Check `isinstance(rule, ComponentMap)`, `isinstance(rule, MultiComponentMap)`, etc. — **note**:
check `MultiComponentMap` before/independent of `ComponentMap` (they're siblings, not
superclass/subclass, so order doesn't strictly matter here, but verify this assumption by checking
the actual class hierarchy in `pysdmx.model.map` rather than assuming). Emit the same shape as the
input dicts above, with `"type"` set accordingly and `representation_map` set to the raw
`.values` string (a URN) when it's already a string, or to its `.short_urn`/equivalent if pysdmx
resolved it to a full object when reading back from FMR (check what `ComponentMap.values` actually
contains after a round-trip read from a live FMR, don't just assume it stays a string).

### Behaviour

- `create_structure_map`: probe via `client.get_structure_map(...)`; if found, `ValueError`. Build
  `StructureMap(id=..., agency=..., version=..., name=..., description=...,
  source=_resolve_structure_ref(source_structure), target=_resolve_structure_ref(target_structure),
  maps=[_dict_to_map_rule(m) for m in maps])`. Submit.
- `update_structure_map`: fetch current (raise `ValueError` if `NotFound`). Every rule type exposes
  `.target` (a `str` for single-component rules, a `Sequence[str]` for `MultiComponentMap` —
  normalise with `str(rule.target)` as the matching key, exactly as planned). Validate:
  `add_maps` must target ids with **no** existing rule; `modify_maps`/`remove_map_targets` must
  target ids that **do** have an existing rule. Merge: start from `current.maps`, drop any rule
  whose `str(.target)` is in `remove_map_targets`, replace any rule whose `str(.target)` matches a
  `modify_maps` entry's target (full replace), append all of `add_maps` (converted via
  `_dict_to_map_rule`). Rebuild `StructureMap` with same id/agency/version/source/target, submit.

  For `modify_maps`/`add_maps` target-matching before conversion, you need the *target* of the
  incoming dict *before* building the pysdmx object — for `"fixed_value"`/`"implicit"`/
  `"date_pattern"`/`"component"` that's `d["target"]` (a string); for `"multi_component"` it's
  `str(d["target"])` (matching the `str(list)` form used as the key for existing rules) — be
  careful to apply `str(...)` consistently on both sides of every comparison.

### `_submit_result`

Same small helper, copied into this file.

## Tests — `tests/test_structure_maps.py`

Build the full fixture chain yourself (ConceptScheme -> Codelist -> DSD -> 2 Dataflows, via the
modules from subtasks 02-04), plus a `RepresentationMap` and a `MultiRepresentationMap` (via
subtask 05's module). Then create a `StructureMap` whose `maps` include **at least one of each**
rule type: `component` (referencing the `RepresentationMap`), `multi_component` (referencing the
`MultiRepresentationMap`), `fixed_value`, `implicit`, `date_pattern`. Cover:
- Create succeeds with all 5 rule types present; `get_structure_map` round-trips them (check each
  rule shows up with the right `"type"` and fields).
- Duplicate-create raises `ValueError`.
- `update_structure_map`: add a new rule (new target succeeds; existing target raises), modify an
  existing rule (existing target succeeds; missing target raises), remove a rule (existing target
  succeeds; missing target raises).
- `dry_run=True` doesn't mutate.

Use test-scoped/prefixed ids throughout.

## Definition of done

Files created, `get_errors` clean, tests pass or skip cleanly, `server.py` untouched. If you hit a
genuine ambiguity about `ComponentMap`/`MultiComponentMap` class hierarchy or the exact shape of
`.values` after a read-back, note it explicitly in your final summary rather than silently guessing.
