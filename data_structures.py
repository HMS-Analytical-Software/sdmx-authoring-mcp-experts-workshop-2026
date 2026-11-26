"""Tool implementations for creating/updating/reading FMR data structures."""

from __future__ import annotations

import re
from collections.abc import Mapping
from typing import cast

import urn
from facet_utils import facets_from_dict, facets_to_dict
from fmr_client import FmrClient
from json_types import (
    ComponentUpdate,
    ComponentValues,
    GroupValues,
    SubmissionResultValues,
)
from pysdmx.errors import NotFound
from pysdmx.model import (
    Component,
    Components,
    DataStructureDefinition,
    DataType,
    ItemReference,
    Role,
)
from pysdmx.model.dataflow import Group

_ROLE_MAP = {
    "dimension": Role.DIMENSION,
    "attribute": Role.ATTRIBUTE,
    "measure": Role.MEASURE,
}
_ROLE_NAMES = {role: name for name, role in _ROLE_MAP.items()}
_CONCEPT_SCHEME_URN = re.compile(
    r"(?:urn:sdmx:[^.]+\.[^.]+\.[^.]+\.[^.]+\.)?ConceptScheme=([^:]+):([^()]+)\(([^()]+)\)"
)
_CONCEPT_URN = re.compile(
    r"(?:urn:sdmx:[^.]+\.[^.]+\.[^.]+\.[^.]+\.)?Concept=([^:]+):([^()]+)\(([^()]+)\)\.([^.]+)"
)


def _scheme_coordinates(reference: object) -> dict[str, str]:
    if isinstance(reference, dict):
        agency = reference.get("agency")
        id_ = reference.get("id")
        version = reference.get("version")
        if not all(
            isinstance(value, str) and value for value in (agency, id_, version)
        ):
            raise ValueError(
                "A concept scheme reference requires non-empty agency, id, and version."
            )
        coordinates = {
            "agency": cast(str, agency),
            "id": cast(str, id_),
            "version": cast(str, version),
        }
    elif isinstance(reference, str):
        match = _CONCEPT_SCHEME_URN.fullmatch(reference)
        if match is None:
            raise ValueError("A concept scheme reference must be coordinates or a URN.")
        coordinates = cast(
            dict[str, str],
            dict(zip(("agency", "id", "version"), match.groups())),
        )
    else:
        raise ValueError("A concept scheme reference must be coordinates or a URN.")

    return coordinates


def _codelist_urn(reference: str | dict | None) -> str | None:
    if reference is None:
        return None
    if isinstance(reference, str) and reference:
        return reference
    if not isinstance(reference, dict):
        raise ValueError("A codelist reference must be a URN or coordinate dict.")
    try:
        return urn.build_urn(
            "Codelist",
            reference["agency"],
            reference["id"],
            reference["version"],
        )
    except KeyError as exc:
        raise ValueError(
            "A codelist reference requires agency, id, and version."
        ) from exc


def _dict_to_component(
    values: Mapping[str, object], existing: Component | None = None
) -> Component:
    """Build a component after validating its role and attachment level."""
    if not isinstance(values, dict):
        raise ValueError("Each component must be a dictionary.")
    component_id = values.get("id")
    if not isinstance(component_id, str) or not component_id:
        raise ValueError("Each component must have a non-empty 'id'.")

    role_name = values.get("role")
    if not isinstance(role_name, str) or role_name not in _ROLE_MAP:
        raise ValueError(
            "Component role must be one of 'dimension', 'attribute', or 'measure'."
        )
    attachment_level = values.get("attachment_level")
    if role_name == "attribute" and not attachment_level:
        raise ValueError("'attachment_level' is required for attribute components.")
    if role_name != "attribute" and attachment_level is not None:
        raise ValueError("'attachment_level' is only allowed for attribute components.")

    required = values.get("required")
    if not isinstance(required, bool):
        raise ValueError("Component 'required' must be a boolean.")
    concept_id = values.get("concept_id")
    if concept_id is None and existing is not None:
        concept_id = (
            existing.concept.item_id
            if isinstance(existing.concept, ItemReference)
            else existing.concept.id
        )
    if not isinstance(concept_id, str) or not concept_id:
        raise ValueError("Each component must have a non-empty 'concept_id'.")
    if (
        existing is not None
        and "concept_scheme" not in values
        and "concept_id" not in values
    ):
        concept_reference = existing.concept
    else:
        scheme_reference = values.get("concept_scheme")
        if scheme_reference is None and existing is not None:
            existing_values = _component_to_dict(existing)
            scheme_reference = existing_values.get("concept_scheme")
        scheme = _scheme_coordinates(scheme_reference)
        concept_reference = ItemReference(
            sdmx_type="Concept",
            agency=scheme["agency"],
            id=scheme["id"],
            version=scheme["version"],
            item_id=concept_id,
        )
    if "data_type" in values:
        data_type = (
            DataType(values["data_type"]) if values["data_type"] is not None else None
        )
    else:
        data_type = existing.local_dtype if existing else None
    if "local_facets" in values:
        local_facets = facets_from_dict(
            values["local_facets"],
            field_name="Component 'local_facets'",
            existing=existing.local_facets if existing else None,
        )
    else:
        local_facets = existing.local_facets if existing else None
    if "codelist" in values:
        codelist_ref = _codelist_urn(cast(str | dict | None, values["codelist"]))
    else:
        codelist_ref = existing.local_enum_ref if existing else None

    return Component(
        id=component_id,
        required=required,
        role=_ROLE_MAP[role_name],
        concept=concept_reference,
        local_dtype=data_type,
        local_facets=local_facets,
        local_enum_ref=(
            urn.expand_urn(codelist_ref, "Codelist") if codelist_ref else None
        ),
        name=cast(str | None, values.get("name", existing.name if existing else None)),
        description=cast(
            str | None,
            values.get("description", existing.description if existing else None),
        ),
        attachment_level=cast(str | None, attachment_level),
    )


def _component_to_dict(component: Component) -> dict:
    if isinstance(component.concept, ItemReference):
        concept_scheme: dict[str, str | None] | None = {
            "agency": component.concept.agency,
            "id": component.concept.id,
            "version": component.concept.version,
        }
        concept_id = component.concept.item_id
    else:
        concept = component.concept
        concept_urn = getattr(concept, "urn", None)
        match = _CONCEPT_URN.search(concept_urn or "")
        concept_scheme = (
            dict(zip(("agency", "id", "version"), match.groups()[:3]))
            if match
            else {
                "agency": getattr(concept, "agency", None),
                "id": getattr(concept, "scheme_id", None),
                "version": getattr(concept, "version", None),
            }
        )
        if concept_scheme is not None and not all(
            isinstance(value, str) and value for value in concept_scheme.values()
        ):
            concept_scheme = None
        concept_id = match.group(4) if match else concept.id

    return {
        "id": component.id,
        "role": _ROLE_NAMES[component.role],
        "required": component.required,
        "concept_scheme": concept_scheme,
        "concept_id": concept_id,
        "data_type": component.local_dtype.value if component.local_dtype else None,
        "codelist": component.local_enum_ref,
        "local_facets": facets_to_dict(component.local_facets),
        "name": component.name,
        "description": component.description,
        "attachment_level": component.attachment_level,
    }


def _groups_from_dict(
    groups: list[GroupValues] | None, components: dict[str, Component]
) -> list[Group]:
    if groups is not None and not isinstance(groups, (list, tuple)):
        raise ValueError("Groups must be a list of dictionaries.")
    result = []
    group_ids = set()
    for values in groups or []:
        if not isinstance(values, dict):
            raise ValueError("Each group must be a dictionary.")
        group_id = values.get("id")
        if not isinstance(group_id, str) or not group_id:
            raise ValueError("Each group must have a non-empty 'id'.")
        if group_id in group_ids:
            raise ValueError("Groups must have unique ids.")
        group_ids.add(group_id)
        dimensions = values.get("dimensions")
        if (
            not isinstance(dimensions, (list, tuple))
            or not dimensions
            or not all(isinstance(item, str) and item for item in dimensions)
        ):
            raise ValueError("Each group requires a non-empty 'dimensions' list.")
        missing_or_invalid = [
            item
            for item in dimensions
            if item not in components or components[item].role != Role.DIMENSION
        ]
        if missing_or_invalid:
            raise ValueError(
                f"Group '{group_id}' references non-existent or non-dimension "
                f"component(s) {sorted(set(missing_or_invalid))}."
            )
        result.append(Group(id=group_id, dimensions=list(dimensions)))
    return result


def _dsd_to_dict(dsd: DataStructureDefinition) -> dict:
    return {
        "id": dsd.id,
        "agency": dsd.agency,
        "version": dsd.version,
        "name": dsd.name,
        "description": dsd.description,
        "components": [_component_to_dict(c) for c in dsd.components],
        "groups": [
            {"id": group.id, "dimensions": list(group.dimensions)}
            for group in (dsd.groups or [])
        ],
    }


def list_data_structures(client: FmrClient, agency: str) -> list[dict]:
    """List all data structures maintained by ``agency``."""
    return [_dsd_to_dict(dsd) for dsd in client.list_data_structures(agency)]


def get_data_structure(
    client: FmrClient, agency: str, data_structure_id: str, version: str = "~"
) -> dict:
    """Return a single data structure. Raises ``ValueError`` if it does not exist."""
    try:
        dsd = client.get_data_structure(agency, data_structure_id, version)
    except NotFound as exc:
        raise ValueError(
            f"DataStructureDefinition '{agency}:{data_structure_id}({version})' not found."
        ) from exc
    return _dsd_to_dict(dsd)


def create_data_structure(
    client: FmrClient,
    agency: str,
    data_structure_id: str,
    version: str,
    name: str,
    description: str | None,
    components: list[ComponentValues],
    groups: list[GroupValues] | None = None,
    dry_run: bool = False,
) -> SubmissionResultValues:
    """Create a new data structure definition."""
    try:
        client.get_data_structure(agency, data_structure_id, version)
    except NotFound:
        pass
    else:
        raise ValueError(
            f"DataStructureDefinition '{agency}:{data_structure_id}({version})' "
            "already exists; use update_data_structure instead."
        )

    if not components:
        raise ValueError("A data structure must contain at least one component.")
    if any(not isinstance(component, dict) for component in components):
        raise ValueError("Each component must be a dictionary.")
    component_ids = [component.get("id") for component in components]
    if any(
        not isinstance(component_id, str) or not component_id
        for component_id in component_ids
    ):
        raise ValueError("Each component must have a non-empty 'id'.")
    if len(component_ids) != len(set(component_ids)):
        raise ValueError("Data structure components must have unique ids.")

    converted_components = [_dict_to_component(c) for c in components]
    components_by_id = {component.id: component for component in converted_components}
    converted_groups = _groups_from_dict(groups, components_by_id)

    dsd = DataStructureDefinition(
        id=data_structure_id,
        agency=agency,
        version=version,
        name=name,
        description=description,
        components=Components(converted_components),
        groups=converted_groups,
    )
    return client.submit(dsd, dry_run=dry_run).to_dict()


def update_data_structure(
    client: FmrClient,
    agency: str,
    data_structure_id: str,
    version: str,
    add_components: list[ComponentValues] | None = None,
    modify_components: list[ComponentUpdate] | None = None,
    remove_component_ids: list[str] | None = None,
    groups: list[GroupValues] | None = None,
    dry_run: bool = False,
) -> SubmissionResultValues:
    """Add, replace, and remove components in an existing data structure."""
    try:
        current = client.get_data_structure(agency, data_structure_id, version)
    except NotFound as exc:
        raise ValueError(
            f"DataStructureDefinition '{agency}:{data_structure_id}({version})' "
            "does not exist; use create_data_structure to create it."
        ) from exc

    existing_by_id = {component.id: component for component in current.components}
    if any(
        not isinstance(component, dict)
        for component in [*(add_components or []), *(modify_components or [])]
    ):
        raise ValueError("Each added or modified component must be a dictionary.")
    raw_add_ids = [component.get("id") for component in (add_components or [])]
    raw_modify_ids = [component.get("id") for component in (modify_components or [])]
    remove_ids = remove_component_ids or []
    for component_id in [*raw_add_ids, *raw_modify_ids, *remove_ids]:
        if not isinstance(component_id, str) or not component_id:
            raise ValueError("Component ids must be non-empty strings.")
    add_ids = cast(list[str], raw_add_ids)
    modify_ids = cast(list[str], raw_modify_ids)
    remove_ids = cast(list[str], remove_ids)

    duplicate_add_ids = set(add_ids) & existing_by_id.keys()
    duplicate_add_ids.update(
        component_id for component_id in add_ids if add_ids.count(component_id) > 1
    )
    if duplicate_add_ids:
        raise ValueError(
            f"Component(s) {sorted(duplicate_add_ids)} already exist in "
            f"'{agency}:{data_structure_id}({version})'; use modify_components instead."
        )

    missing = (set(modify_ids) | set(remove_ids)) - existing_by_id.keys()
    if missing:
        raise ValueError(
            f"Cannot modify or remove non-existent component(s) {sorted(missing)} in "
            f"'{agency}:{data_structure_id}({version})'."
        )
    if len(modify_ids) != len(set(modify_ids)) or len(remove_ids) != len(
        set(remove_ids)
    ):
        raise ValueError("A component may only be modified or removed once per update.")
    if set(modify_ids) & set(remove_ids):
        raise ValueError(
            "A component cannot be modified and removed in the same update."
        )

    modifications = {}
    for component in modify_components or []:
        existing_component = existing_by_id[component["id"]]
        component_values = {**_component_to_dict(existing_component), **component}
        if (
            component_values.get("role") != "attribute"
            and "attachment_level" not in component
        ):
            component_values["attachment_level"] = None
        if (
            component_values.get("concept_scheme") is None
            and "concept_scheme" not in component
            and "concept_id" not in component
        ):
            component_values.pop("concept_scheme", None)
            component_values.pop("concept_id", None)
        modifications[component["id"]] = _dict_to_component(
            component_values, existing=existing_component
        )
    additions = [_dict_to_component(component) for component in (add_components or [])]
    resulting_components = {
        component_id: component
        for component_id, component in existing_by_id.items()
        if component_id not in set(remove_ids)
    }
    resulting_components.update(modifications)
    resulting_components.update({component.id: component for component in additions})
    if groups is None:
        for group in current.groups or []:
            invalid_dimensions = [
                dimension_id
                for dimension_id in group.dimensions
                if dimension_id not in resulting_components
                or resulting_components[dimension_id].role != Role.DIMENSION
            ]
            if invalid_dimensions:
                raise ValueError(
                    f"Cannot remove or change dimension(s) {sorted(invalid_dimensions)} "
                    f"referenced by group '{group.id}'."
                )
        updated_groups = list(current.groups or [])
    else:
        updated_groups = _groups_from_dict(groups, resulting_components)
    removals = set(remove_ids)
    merged_components = [
        modifications.get(component.id, component)
        for component in current.components
        if component.id not in removals
    ]
    merged_components.extend(additions)

    updated = DataStructureDefinition(
        id=current.id,
        agency=current.agency,
        version=current.version,
        name=current.name,
        description=current.description,
        components=Components(merged_components),
        groups=updated_groups,
    )
    return client.submit(updated, dry_run=dry_run).to_dict()
