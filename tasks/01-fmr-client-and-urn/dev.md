# Subtask 01 (dev): URN helper + FmrClient read methods

**Read [`../00-shared-context.md`](../00-shared-context.md) in full first.**

Depends on: nothing (do this subtask first).

## Objective

Add the low-level building blocks that every later subtask depends on:
1. A new `urn.py` module with a single `build_urn()` helper.
2. New read methods on `FmrClient` (in `fmr_client.py`) for concept schemes, data structures,
   dataflows, structure maps and representation maps.

No new MCP tools are registered in this subtask (that happens in subtask 07). No module-level
business logic (validation, create/update semantics) lives here either — just thin, direct wrappers
around `pysdmx.api.fmr.RegistryClient` plus the REST-workaround pattern already used by
`FmrClient.list_codelists()`.

## 1. `urn.py` (new file)

```python
"""Helper for building SDMX short-URN references to existing artefacts."""

def build_urn(sdmx_class: str, agency: str, id_: str, version: str) -> str:
    """Build a short-URN reference, e.g. build_urn("Codelist", "BIS", "CL_FREQ", "1.0")."""
    return f"{sdmx_class}={agency}:{id_}({version})"
```

That's it — no extra logic, no validation. Keep it this small.

## 2. `fmr_client.py` additions

Open [`../../fmr_client.py`](../../fmr_client.py) and study `get_codelist` / `list_codelists` /
`get_agencies` — your new methods must look and read exactly like those. Add these methods to the
`FmrClient` class, in the "Reads" section:

```python
def get_concept_scheme(self, agency: str, id: str, version: str = "+") -> ConceptScheme:
    """Return a single concept scheme. Raises pysdmx.errors.NotFound if absent."""
    return self._registry.get_concepts(agency, id, version)

def list_concept_schemes(self, agency: str) -> list[ConceptScheme]:
    """Return all concept schemes maintained by ``agency``.

    ``RegistryClient`` has no wildcard listing method for concept schemes, so this
    queries the structure REST API directly and parses the response (same pattern as
    ``list_codelists``).
    """
    url = f"{self._settings.fmr_sdmx_url}/structure/conceptscheme/{agency}/all/all"
    response = httpx.get(
        url,
        headers={"Accept": "application/vnd.sdmx.structure+xml;version=3.0.0"},
        timeout=30.0,
    )
    if response.status_code == 404:
        return []
    response.raise_for_status()
    message = read_sdmx(response.text)
    return [s for s in (message.structures or []) if isinstance(s, ConceptScheme)]

def get_data_structure(self, agency: str, id: str, version: str = "+") -> DataStructureDefinition:
    """Return a single data structure. Raises ``ValueError`` if not found (pysdmx returns an
    empty sequence rather than raising NotFound for this call)."""
    results = self._registry.get_data_structures(agency, id, version)
    if not results:
        raise NotFound(
            "Not found",
            f"DataStructureDefinition '{agency}:{id}({version})' not found.",
        )
    return results[0]

def list_data_structures(self, agency: str) -> list[DataStructureDefinition]:
    """Return all data structures maintained by ``agency`` (wildcard natively supported)."""
    return list(self._registry.get_data_structures(agency, "*", "~"))

def get_dataflows(
    self, agency: str = "*", dataflow_id: str = "*", version: str = "~"
) -> list[Dataflow]:
    """Return the dataflow(s) matching the supplied parameters (wildcards supported)."""
    return list(self._registry.get_dataflows(agency, dataflow_id, version))

def get_dataflow_structure(self, agency: str, dataflow_id: str, version: str = "~") -> DataflowInfo:
    """Return a dataflow's core info plus its resolved schema (components)."""
    return self._registry.get_dataflow_details(
        agency, dataflow_id, version, detail="schema"
    )

def get_structure_map(self, agency: str, id: str, version: str = "+") -> StructureMap:
    """Return a single structure map. Raises pysdmx.errors.NotFound if absent."""
    return self._registry.get_mapping(agency, id, version)

def list_structure_maps(self, agency: str) -> list[StructureMap]:
    """Return all structure maps maintained by ``agency`` (direct REST, same pattern as
    ``list_codelists``; ``RegistryClient`` has no wildcard listing for structure maps)."""
    url = f"{self._settings.fmr_sdmx_url}/structure/structuremap/{agency}/all/all"
    response = httpx.get(
        url,
        headers={"Accept": "application/vnd.sdmx.structure+xml;version=3.0.0"},
        timeout=30.0,
    )
    if response.status_code == 404:
        return []
    response.raise_for_status()
    message = read_sdmx(response.text)
    return [s for s in (message.structures or []) if isinstance(s, StructureMap)]

def get_representation_map(
    self, agency: str, id: str, version: str = "+"
) -> RepresentationMap:
    """Return a single (single-source/-target) representation map.

    Raises ``ValueError`` if the id resolves to a ``MultiRepresentationMap`` instead (use
    ``get_multi_representation_map`` for that case).
    """
    result = self._registry.get_code_map(agency, id, version)
    if isinstance(result, MultiRepresentationMap):
        raise ValueError(
            f"'{agency}:{id}({version})' is a MultiRepresentationMap; "
            "use get_multi_representation_map instead."
        )
    return result

def list_representation_maps(self, agency: str) -> list[RepresentationMap]:
    """Return all single-source/-target representation maps maintained by ``agency``."""
    url = f"{self._settings.fmr_sdmx_url}/structure/representationmap/{agency}/all/all"
    response = httpx.get(
        url,
        headers={"Accept": "application/vnd.sdmx.structure+xml;version=3.0.0"},
        timeout=30.0,
    )
    if response.status_code == 404:
        return []
    response.raise_for_status()
    message = read_sdmx(response.text)
    return [s for s in (message.structures or []) if isinstance(s, RepresentationMap)]

def get_multi_representation_map(
    self, agency: str, id: str, version: str = "+"
) -> MultiRepresentationMap:
    """Return a single multi-source/-target representation map.

    Raises ``ValueError`` if the id resolves to a plain ``RepresentationMap`` instead.
    """
    result = self._registry.get_code_map(agency, id, version)
    if not isinstance(result, MultiRepresentationMap):
        raise ValueError(
            f"'{agency}:{id}({version})' is a RepresentationMap, not a "
            "MultiRepresentationMap; use get_representation_map instead."
        )
    return result

def list_multi_representation_maps(self, agency: str) -> list[MultiRepresentationMap]:
    """Return all multi-source/-target representation maps maintained by ``agency``."""
    url = f"{self._settings.fmr_sdmx_url}/structure/representationmap/{agency}/all/all"
    response = httpx.get(
        url,
        headers={"Accept": "application/vnd.sdmx.structure+xml;version=3.0.0"},
        timeout=30.0,
    )
    if response.status_code == 404:
        return []
    response.raise_for_status()
    message = read_sdmx(response.text)
    return [s for s in (message.structures or []) if isinstance(s, MultiRepresentationMap)]
```

Notes:
- Add the needed imports to the top of `fmr_client.py`:
  `from pysdmx.model import (ConceptScheme, DataStructureDefinition, Dataflow, DataflowInfo,
  StructureMap, RepresentationMap, MultiRepresentationMap)`. Check which of these pysdmx actually
  re-exports from the top-level `pysdmx.model` package (it should be all of them — verify with
  `python -c "from pysdmx.model import ConceptScheme, DataStructureDefinition, Dataflow, DataflowInfo, StructureMap, RepresentationMap, MultiRepresentationMap"`
  and fix any import path that fails, e.g. falling back to the specific submodule).
- `get_data_structure`/`list_data_structures` use `self._registry.get_data_structures` (plural) —
  there is no singular `get_data_structure` on `RegistryClient`; that's why we filter/index `[0]`.
- Do not change the existing `submit()` method or any existing method.

## Definition of done

- `urn.py` exists with exactly the `build_urn` function above (or equivalent, same behaviour).
- All 10 new methods added to `FmrClient` in `fmr_client.py`, following the docstring style of
  existing methods (one-line summary, `Args`/`Returns` only if genuinely useful — look at the
  existing file for the exact level of verbosity, don't over-document).
- Run `get_errors` on `fmr_client.py` and `urn.py` — must be clean (no import errors, no syntax
  errors, no type errors).
- No test file is required for this subtask (these methods are exercised indirectly by subtasks
  02–06's tests). If you want to sanity-check manually, you can run a short Python snippet against
  a local FMR if one is reachable, but this is optional.
