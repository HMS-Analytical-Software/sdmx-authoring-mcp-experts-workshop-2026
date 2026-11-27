# /// script
# dependencies = [
#     "mcp<2",
#     "pysdmx[xml]",
#     "httpx",
#     "pydantic-settings",
# ]
# ///
"""FastMCP server exposing agency and codelist authoring tools for the lab FMR.

Run directly with `uv run server.py` - agencies.py/codelists.py/config.py/
fmr_client.py are plain sibling modules (no package install needed).
"""

from __future__ import annotations

from mcp.server.fastmcp import FastMCP

import agencies
import codelists
import concept_schemes
import data_structures
import dataflows
import representation_maps
import structure_maps
from config import get_settings
from fmr_client import FmrClient
from json_types import (
    ArtefactReference,
    ComponentUpdate,
    ComponentValues,
    ConceptUpdateValues,
    ConceptValues,
    GroupValues,
    MultiValueMapValues,
    StructureMapRuleValues,
    StructureReference,
    SubmissionResultValues,
    ValueMapValues,
)

settings = get_settings()

mcp = FastMCP(
    name="sdmx-authoring",
    instructions=(
        "Create and update SDMX agencies and codelists in the lab's Fusion "
        "Metadata Registry (FMR), and author mappings in this order: "
        "ConceptScheme -> Codelist -> DataStructureDefinition -> Dataflow -> "
        "RepresentationMap (or MultiRepresentationMap) -> StructureMap. "
        "Use get_dataflow_structure to discover component ids before mapping; "
        "create referenced representation maps first. Agencies are organised "
        "per parent (e.g. 'SDMX' lists top-level agencies such as BIS). "
        "Codelist updates merge codes into the existing id+version. "
        "dry_run=true previews any create/update without changing the registry."
    ),
    host=settings.host,
    port=settings.port,
)


def _client() -> FmrClient:
    return FmrClient(settings)


@mcp.tool()
def list_agencies(parent_agency: str) -> list[dict]:
    """List the agencies maintained under ``parent_agency`` (e.g. 'SDMX' for
    top-level agencies, or an existing agency id such as 'BIS' for its
    sub-agencies).
    """
    return agencies.list_agencies(_client(), parent_agency)


@mcp.tool()
def create_agency(
    parent_agency: str,
    agency_id: str,
    name: str,
    description: str | None = None,
    contacts: list[dict] | None = None,
    dry_run: bool = False,
) -> SubmissionResultValues:
    """Create a new agency under ``parent_agency``. Fails if it already exists."""
    return agencies.create_agency(
        _client(), parent_agency, agency_id, name, description, contacts, dry_run
    )


@mcp.tool()
def update_agency(
    parent_agency: str,
    agency_id: str,
    name: str | None = None,
    description: str | None = None,
    contacts: list[dict] | None = None,
    dry_run: bool = False,
) -> SubmissionResultValues:
    """Update an existing agency under ``parent_agency``. Fails if it does not
    exist. Fields left unset keep their current value.
    """
    return agencies.update_agency(
        _client(), parent_agency, agency_id, name, description, contacts, dry_run
    )


@mcp.tool()
def list_codelists(agency: str) -> list[dict]:
    """List compact codelist summaries for every version maintained by ``agency``.

    Results include ``code_count`` but not code items. Use ``get_codelist`` to
    retrieve the codes and their names/descriptions.
    """
    return codelists.list_codelists(_client(), agency)


@mcp.tool()
def list_all_codelists() -> list[dict]:
    """List every codelist across all agencies.

    Returns each codelist's id, agency, version, name, description, and code count.
    """
    return codelists.list_all_codelists(_client())


@mcp.tool()
def get_codelist(agency: str, codelist_id: str, version: str = "~") -> dict:
    """Retrieve a codelist including all codes, names, and descriptions.

    Supply its agency and codelist_id (from ``list_codelists`` or a data
    structure's codelist reference). Omit version or use ``'~'`` for the latest
    version, or supply an explicit version such as ``'1.0'``.
    """
    return codelists.get_codelist(_client(), agency, codelist_id, version)


@mcp.tool()
def create_codelist(
    agency: str,
    codelist_id: str,
    version: str,
    name: str,
    description: str | None = None,
    codes: list[dict] | None = None,
    dry_run: bool = False,
) -> SubmissionResultValues:
    """Create a new codelist. Fails if this id+version already exists."""
    return codelists.create_codelist(
        _client(), agency, codelist_id, version, name, description, codes, dry_run
    )


@mcp.tool()
def update_codelist(
    agency: str,
    codelist_id: str,
    version: str,
    add_codes: list[dict] | None = None,
    modify_codes: list[dict] | None = None,
    dry_run: bool = False,
) -> SubmissionResultValues:
    """Add and/or modify codes in an existing codelist, in place (same
    id+version, no automatic version bump). Fails if the codelist does not
    exist, if an ``add_codes`` id already exists, or if a ``modify_codes`` id
    does not exist.
    """
    return codelists.update_codelist(
        _client(), agency, codelist_id, version, add_codes, modify_codes, dry_run
    )


@mcp.tool()
def list_concept_schemes(agency: str) -> list[dict]:
    """List concept schemes maintained by ``agency``."""
    return concept_schemes.list_concept_schemes(_client(), agency)


@mcp.tool()
def get_concept_scheme(agency: str, concept_scheme_id: str, version: str = "~") -> dict:
    """Return a concept scheme. Omit version or use ``'~'`` for the latest."""
    return concept_schemes.get_concept_scheme(
        _client(), agency, concept_scheme_id, version
    )


@mcp.tool()
def create_concept_scheme(
    agency: str,
    concept_scheme_id: str,
    version: str,
    name: str,
    description: str | None = None,
    concepts: list[ConceptValues] | None = None,
    dry_run: bool = False,
) -> SubmissionResultValues:
    """Create a concept scheme with its concepts.

    Each concept has ``id`` and ``name``, with optional ``description``,
    ``data_type``, ``codelist`` (URN or coordinates), and ``facets``.
    """
    return concept_schemes.create_concept_scheme(
        _client(),
        agency,
        concept_scheme_id,
        version,
        name,
        description,
        concepts,
        dry_run,
    )


@mcp.tool()
def update_concept_scheme(
    agency: str,
    concept_scheme_id: str,
    version: str,
    add_concepts: list[ConceptValues] | None = None,
    modify_concepts: list[ConceptUpdateValues] | None = None,
    dry_run: bool = False,
) -> SubmissionResultValues:
    """Add or partially modify concepts in an existing concept scheme.

    Entries use ``id`` and optional ``name``, ``description``, ``data_type``,
    ``codelist``, and ``facets``; omitted fields on modifications are retained.
    """
    return concept_schemes.update_concept_scheme(
        _client(),
        agency,
        concept_scheme_id,
        version,
        add_concepts,
        modify_concepts,
        dry_run,
    )


@mcp.tool()
def list_data_structures(agency: str) -> list[dict]:
    """List data structures maintained by ``agency``."""
    return data_structures.list_data_structures(_client(), agency)


@mcp.tool()
def get_data_structure(agency: str, data_structure_id: str, version: str = "~") -> dict:
    """Return a data structure definition.

    Omit version or use ``'~'`` for the latest version.
    """
    return data_structures.get_data_structure(
        _client(), agency, data_structure_id, version
    )


@mcp.tool()
def create_data_structure(
    agency: str,
    data_structure_id: str,
    version: str,
    name: str,
    description: str | None,
    components: list[ComponentValues],
    groups: list[GroupValues] | None = None,
    dry_run: bool = False,
) -> SubmissionResultValues:
    """Create a data structure definition with components and optional groups.

    Components require ``id``, ``role``, ``required``, ``concept_id``, and
    ``concept_scheme`` (URN or coordinates); optional fields are
    ``attachment_level``, ``data_type``, ``codelist``, ``local_facets``,
    ``name``, and ``description``. Groups use ``{id, dimensions}``.
    """
    return data_structures.create_data_structure(
        _client(),
        agency,
        data_structure_id,
        version,
        name,
        description,
        components,
        groups,
        dry_run,
    )


@mcp.tool()
def update_data_structure(
    agency: str,
    data_structure_id: str,
    version: str,
    add_components: list[ComponentValues] | None = None,
    modify_components: list[ComponentUpdate] | None = None,
    remove_component_ids: list[str] | None = None,
    groups: list[GroupValues] | None = None,
    dry_run: bool = False,
) -> SubmissionResultValues:
    """Add, partially modify, or remove components in a data structure.

    Add and modify entries use the component shape of ``create_data_structure``;
    modifications retain omitted fields. ``remove_component_ids`` is a list of
    ids. Optional ``groups`` replaces the full list using ``{id, dimensions}``.
    Set ``attachment_level`` to null when changing an attribute to another role.
    """
    return data_structures.update_data_structure(
        _client(),
        agency,
        data_structure_id,
        version,
        add_components,
        modify_components,
        remove_component_ids,
        groups,
        dry_run,
    )


@mcp.tool()
def list_dataflows(agency: str) -> list[dict]:
    """List dataflows maintained by ``agency``."""
    return dataflows.list_dataflows(_client(), agency)


@mcp.tool()
def get_dataflow_structure(agency: str, dataflow_id: str, version: str = "~") -> dict:
    """Return a dataflow and its resolved component definitions.

    Omit version or use ``'~'`` for the latest version.
    """
    return dataflows.get_dataflow_structure(_client(), agency, dataflow_id, version)


@mcp.tool()
def create_dataflow(
    agency: str,
    dataflow_id: str,
    version: str,
    name: str,
    description: str | None,
    data_structure: ArtefactReference,
    dry_run: bool = False,
) -> SubmissionResultValues:
    """Create a dataflow referencing a data structure definition."""
    return dataflows.create_dataflow(
        _client(),
        agency,
        dataflow_id,
        version,
        name,
        description,
        data_structure,
        dry_run,
    )


@mcp.tool()
def list_representation_maps(agency: str) -> list[dict]:
    """List single-source representation maps maintained by ``agency``."""
    return representation_maps.list_representation_maps(_client(), agency)


@mcp.tool()
def get_representation_map(
    agency: str, representation_map_id: str, version: str = "~"
) -> dict:
    """Return a single-source representation map.

    Omit version or use ``'~'`` for the latest version.
    """
    return representation_maps.get_representation_map(
        _client(), agency, representation_map_id, version
    )


@mcp.tool()
def create_representation_map(
    agency: str,
    representation_map_id: str,
    version: str,
    name: str,
    description: str | None,
    source: ArtefactReference,
    target: ArtefactReference,
    value_maps: list[ValueMapValues],
    dry_run: bool = False,
) -> SubmissionResultValues:
    """Create a representation map between two codelists or enumerations.

    Each ``value_maps`` entry has ``source`` and ``target``, plus optional
    ``valid_from`` and ``valid_to`` ISO datetimes. The current pysdmx writer
    drops validity dates on FMR round trips.
    """
    return representation_maps.create_representation_map(
        _client(),
        agency,
        representation_map_id,
        version,
        name,
        description,
        source,
        target,
        value_maps,
        dry_run,
    )


@mcp.tool()
def update_representation_map(
    agency: str,
    representation_map_id: str,
    version: str,
    add_value_maps: list[ValueMapValues] | None = None,
    modify_value_maps: list[ValueMapValues] | None = None,
    remove_value_maps: list[str] | None = None,
    dry_run: bool = False,
) -> SubmissionResultValues:
    """Add, modify, or remove entries in a representation map.

    ``add_value_maps`` and ``modify_value_maps`` use ``{source, target,
    valid_from?, valid_to?}``; ``remove_value_maps`` lists source values.
    The current pysdmx writer drops validity dates on FMR round trips.
    """
    return representation_maps.update_representation_map(
        _client(),
        agency,
        representation_map_id,
        version,
        add_value_maps,
        modify_value_maps,
        remove_value_maps,
        dry_run,
    )


@mcp.tool()
def list_multi_representation_maps(agency: str) -> list[dict]:
    """List multi-source representation maps maintained by ``agency``."""
    return representation_maps.list_multi_representation_maps(_client(), agency)


@mcp.tool()
def get_multi_representation_map(
    agency: str, representation_map_id: str, version: str = "~"
) -> dict:
    """Return a multi-source representation map.

    Omit version or use ``'~'`` for the latest version.
    """
    return representation_maps.get_multi_representation_map(
        _client(), agency, representation_map_id, version
    )


@mcp.tool()
def create_multi_representation_map(
    agency: str,
    representation_map_id: str,
    version: str,
    name: str,
    description: str | None,
    sources: list[ArtefactReference],
    targets: list[ArtefactReference],
    value_maps: list[MultiValueMapValues],
    dry_run: bool = False,
) -> SubmissionResultValues:
    """Create a representation map with multiple source and target values.

    Each ``value_maps`` entry has source and target string lists, with optional
    ``valid_from`` and ``valid_to`` ISO datetimes. The current pysdmx writer
    drops validity dates on FMR round trips.
    """
    return representation_maps.create_multi_representation_map(
        _client(),
        agency,
        representation_map_id,
        version,
        name,
        description,
        sources,
        targets,
        value_maps,
        dry_run,
    )


@mcp.tool()
def update_multi_representation_map(
    agency: str,
    representation_map_id: str,
    version: str,
    add_value_maps: list[MultiValueMapValues] | None = None,
    modify_value_maps: list[MultiValueMapValues] | None = None,
    remove_value_maps: list[list[str]] | None = None,
    dry_run: bool = False,
) -> SubmissionResultValues:
    """Add, modify, or remove multi-value entries in a representation map.

    Add and modify entries use ``{source: [...], target: [...], valid_from?,
    valid_to?}``; removals list source string arrays. The current pysdmx writer
    drops validity dates on FMR round trips.
    """
    return representation_maps.update_multi_representation_map(
        _client(),
        agency,
        representation_map_id,
        version,
        add_value_maps,
        modify_value_maps,
        remove_value_maps,
        dry_run,
    )


@mcp.tool()
def list_structure_maps(agency: str) -> list[dict]:
    """List structure maps maintained by ``agency``."""
    return structure_maps.list_structure_maps(_client(), agency)


@mcp.tool()
def get_structure_map(agency: str, structure_map_id: str, version: str = "~") -> dict:
    """Return a structure map. Omit version or use ``'~'`` for the latest."""
    return structure_maps.get_structure_map(
        _client(), agency, structure_map_id, version
    )


@mcp.tool()
def create_structure_map(
    agency: str,
    structure_map_id: str,
    version: str,
    name: str,
    description: str | None,
    source_structure: StructureReference,
    target_structure: StructureReference,
    maps: list[StructureMapRuleValues],
    dry_run: bool = False,
) -> SubmissionResultValues:
    """Create a structure map linking source and target structures.

    Each ``maps`` rule has a ``type``: ``component`` uses source, target, and
    representation_map; ``multi_component`` uses source/target lists and
    representation_map; ``fixed_value`` uses target/value and optional
    located_in; ``implicit`` uses source/target; ``date_pattern`` uses
    source/target/pattern/frequency and optional id/locale/pattern_type/
    resolve_period. Targets must be unique.

    Use ``implicit`` for direct copies, including measures such as OBS_VALUE.
    Both ``component`` and ``multi_component`` require ``representation_map``
    as a URN or coordinates (agency, id, version); it cannot be omitted or null.
    """
    return structure_maps.create_structure_map(
        _client(),
        agency,
        structure_map_id,
        version,
        name,
        description,
        source_structure,
        target_structure,
        maps,
        dry_run,
    )


@mcp.tool()
def update_structure_map(
    agency: str,
    structure_map_id: str,
    version: str,
    add_maps: list[StructureMapRuleValues] | None = None,
    modify_maps: list[StructureMapRuleValues] | None = None,
    remove_map_targets: list[str] | None = None,
    dry_run: bool = False,
) -> SubmissionResultValues:
    """Add, modify, or remove rules in a structure map.

    ``add_maps`` and ``modify_maps`` use the rule shapes of
    ``create_structure_map``; modifications identify the existing target.
    ``remove_map_targets`` is a list of target ids (or target lists encoded as
    strings for multi-component rules).
    """
    return structure_maps.update_structure_map(
        _client(),
        agency,
        structure_map_id,
        version,
        add_maps,
        modify_maps,
        remove_map_targets,
        dry_run,
    )


if __name__ == "__main__":
    mcp.run(transport="streamable-http")
