"""Tool implementations for creating/updating/reading FMR representation maps."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from datetime import datetime
from typing import cast

import urn
from fmr_client import FmrClient
from json_types import (
    ArtefactReference,
    MultiValueMapInput,
    SubmissionResultValues,
    ValueMapInput,
)
from pysdmx.errors import NotFound
from pysdmx.model import (
    MultiRepresentationMap,
    MultiValueMap,
    RepresentationMap,
    ValueMap,
)


def _resolve_ref(value: ArtefactReference, sdmx_class: str = "Codelist") -> str:
    if isinstance(value, str) and value:
        if value.startswith(f"{sdmx_class}="):
            return urn.expand_urn(value, sdmx_class)
        return value
    if not isinstance(value, dict):
        raise ValueError("A reference must be a URN or coordinate dict.")
    try:
        agency, id_, version = value["agency"], value["id"], value["version"]
    except KeyError as exc:
        raise ValueError("A reference requires agency, id, and version.") from exc
    if not all(isinstance(item, str) and item for item in (agency, id_, version)):
        raise ValueError("Reference agency, id, and version must be non-empty strings.")
    return urn.expand_urn(urn.build_urn(sdmx_class, agency, id_, version), sdmx_class)


def _parse_datetime(value: str | datetime | None) -> datetime | None:
    if value is None or isinstance(value, datetime):
        return value
    if not isinstance(value, str):
        raise ValueError("Map validity dates must be ISO strings or datetimes.")
    return datetime.fromisoformat(value)


def _value_map_from_dict(values: Mapping[str, object]) -> ValueMap:
    if not isinstance(values, dict):
        raise ValueError("Each value map must be a dictionary.")
    source = values.get("source")
    target = values.get("target")
    if not isinstance(source, str) or not source:
        raise ValueError("A value map requires a non-empty source value.")
    if not isinstance(target, str) or not target:
        raise ValueError("A value map requires a non-empty target value.")
    return ValueMap(
        source=source,
        target=target,
        valid_from=_parse_datetime(
            cast(str | datetime | None, values.get("valid_from"))
        ),
        valid_to=_parse_datetime(cast(str | datetime | None, values.get("valid_to"))),
    )


def _multi_value_map_from_dict(values: Mapping[str, object]) -> MultiValueMap:
    if not isinstance(values, dict):
        raise ValueError("Each multi-value map must be a dictionary.")
    source = values.get("source")
    target = values.get("target")
    if (
        not isinstance(source, (list, tuple))
        or not source
        or not all(isinstance(value, str) and value for value in source)
    ):
        raise ValueError("A multi-value map requires a non-empty source value list.")
    if (
        not isinstance(target, (list, tuple))
        or not target
        or not all(isinstance(value, str) and value for value in target)
    ):
        raise ValueError("A multi-value map requires a non-empty target value list.")
    return MultiValueMap(
        source=source,
        target=target,
        valid_from=_parse_datetime(
            cast(str | datetime | None, values.get("valid_from"))
        ),
        valid_to=_parse_datetime(cast(str | datetime | None, values.get("valid_to"))),
    )


def _multi_source_key(values: object) -> tuple[str, ...]:
    if not isinstance(values, (list, tuple)):
        raise ValueError("Multi-value map source must be a list of strings.")
    return tuple(values)


def _isoformat(value: datetime | None) -> str | None:
    return value.isoformat() if value is not None else None


def _value_map_to_dict(value_map: ValueMap) -> dict:
    return {
        "source": value_map.source,
        "target": value_map.target,
        "valid_from": _isoformat(value_map.valid_from),
        "valid_to": _isoformat(value_map.valid_to),
    }


def _multi_value_map_to_dict(value_map: MultiValueMap) -> dict:
    return {
        "source": list(value_map.source),
        "target": list(value_map.target),
        "valid_from": _isoformat(value_map.valid_from),
        "valid_to": _isoformat(value_map.valid_to),
    }


def _representation_map_to_dict(artefact: RepresentationMap) -> dict:
    return {
        "id": artefact.id,
        "agency": artefact.agency,
        "version": artefact.version,
        "name": artefact.name,
        "description": artefact.description,
        "source": artefact.source,
        "target": artefact.target,
        "value_maps": [_value_map_to_dict(value_map) for value_map in artefact.maps],
    }


def _multi_representation_map_to_dict(
    artefact: MultiRepresentationMap,
) -> dict:
    return {
        "id": artefact.id,
        "agency": artefact.agency,
        "version": artefact.version,
        "name": artefact.name,
        "description": artefact.description,
        "sources": list(artefact.source),
        "targets": list(artefact.target),
        "value_maps": [
            _multi_value_map_to_dict(value_map) for value_map in artefact.maps
        ],
    }


def list_representation_maps(client: FmrClient, agency: str) -> list[dict]:
    """List single-source/-target representation maps maintained by ``agency``."""
    return [
        _representation_map_to_dict(artefact)
        for artefact in client.list_representation_maps(agency)
    ]


def get_representation_map(
    client: FmrClient, agency: str, representation_map_id: str, version: str = "~"
) -> dict:
    """Return one single-source/-target representation map."""
    try:
        artefact = client.get_representation_map(agency, representation_map_id, version)
    except NotFound as exc:
        raise ValueError(
            f"RepresentationMap '{agency}:{representation_map_id}({version})' not found."
        ) from exc
    return _representation_map_to_dict(artefact)


def create_representation_map(
    client: FmrClient,
    agency: str,
    representation_map_id: str,
    version: str,
    name: str,
    description: str | None,
    source: ArtefactReference,
    target: ArtefactReference,
    value_maps: Sequence[ValueMapInput],
    dry_run: bool = False,
) -> SubmissionResultValues:
    """Create a single-source/-target representation map."""
    try:
        client.get_representation_map(agency, representation_map_id, version)
    except NotFound:
        pass
    else:
        raise ValueError(
            f"RepresentationMap '{agency}:{representation_map_id}({version})' "
            "already exists; use update_representation_map instead."
        )

    artefact = RepresentationMap(
        id=representation_map_id,
        agency=agency,
        version=version,
        name=name,
        description=description,
        source=_resolve_ref(source),
        target=_resolve_ref(target),
        maps=[_value_map_from_dict(value_map) for value_map in value_maps],
    )
    return client.submit(artefact, dry_run=dry_run).to_dict()


def update_representation_map(
    client: FmrClient,
    agency: str,
    representation_map_id: str,
    version: str,
    add_value_maps: Sequence[ValueMapInput] | None = None,
    modify_value_maps: Sequence[ValueMapInput] | None = None,
    remove_value_maps: list[str] | None = None,
    dry_run: bool = False,
) -> SubmissionResultValues:
    """Add, replace, and remove value maps by their source value."""
    try:
        current = client.get_representation_map(agency, representation_map_id, version)
    except NotFound as exc:
        raise ValueError(
            f"RepresentationMap '{agency}:{representation_map_id}({version})' "
            "does not exist; use create_representation_map to create it."
        ) from exc

    existing_sources = {value_map.source for value_map in current.maps}
    if any(
        not isinstance(value_map, dict)
        for value_map in [*(add_value_maps or []), *(modify_value_maps or [])]
    ):
        raise ValueError("Each added or modified value map must be a dictionary.")
    raw_add_sources = [value_map.get("source") for value_map in (add_value_maps or [])]
    raw_modify_sources = [
        value_map.get("source") for value_map in (modify_value_maps or [])
    ]
    remove_sources = remove_value_maps or []
    for source_value in [*raw_add_sources, *raw_modify_sources, *remove_sources]:
        if not isinstance(source_value, str) or not source_value:
            raise ValueError("Value map source values must be non-empty strings.")
    add_sources = cast(list[str], raw_add_sources)
    modify_sources = cast(list[str], raw_modify_sources)

    duplicate_adds = set(add_sources) & existing_sources
    duplicate_adds.update(
        source for source in add_sources if add_sources.count(source) > 1
    )
    if duplicate_adds:
        raise ValueError(
            f"Value map source(s) {sorted(duplicate_adds)} already exist in "
            f"'{agency}:{representation_map_id}({version})'; use modify_value_maps instead."
        )
    missing = (set(modify_sources) | set(remove_sources)) - existing_sources
    if missing:
        raise ValueError(
            f"Cannot modify or remove non-existent value map source(s) "
            f"{sorted(missing)} in '{agency}:{representation_map_id}({version})'."
        )
    if len(modify_sources) != len(set(modify_sources)) or len(remove_sources) != len(
        set(remove_sources)
    ):
        raise ValueError("A value map source may only be modified or removed once.")
    if set(modify_sources) & set(remove_sources):
        raise ValueError(
            "A value map cannot be modified and removed in the same update."
        )

    modifications = {
        value_map["source"]: _value_map_from_dict(value_map)
        for value_map in (modify_value_maps or [])
    }
    merged_maps = [
        modifications.get(value_map.source, value_map)
        for value_map in current.maps
        if value_map.source not in remove_sources
    ]
    merged_maps.extend(
        _value_map_from_dict(value_map) for value_map in (add_value_maps or [])
    )
    updated = RepresentationMap(
        id=current.id,
        agency=current.agency,
        version=current.version,
        name=current.name,
        description=current.description,
        source=current.source,
        target=current.target,
        maps=merged_maps,
    )
    return client.submit(updated, dry_run=dry_run).to_dict()


def list_multi_representation_maps(client: FmrClient, agency: str) -> list[dict]:
    """List multi-source/-target representation maps maintained by ``agency``."""
    return [
        _multi_representation_map_to_dict(artefact)
        for artefact in client.list_multi_representation_maps(agency)
    ]


def get_multi_representation_map(
    client: FmrClient, agency: str, representation_map_id: str, version: str = "~"
) -> dict:
    """Return one multi-source/-target representation map."""
    try:
        artefact = client.get_multi_representation_map(
            agency, representation_map_id, version
        )
    except NotFound as exc:
        raise ValueError(
            f"MultiRepresentationMap '{agency}:{representation_map_id}({version})' "
            "not found."
        ) from exc
    return _multi_representation_map_to_dict(artefact)


def create_multi_representation_map(
    client: FmrClient,
    agency: str,
    representation_map_id: str,
    version: str,
    name: str,
    description: str | None,
    sources: list[ArtefactReference],
    targets: list[ArtefactReference],
    value_maps: Sequence[MultiValueMapInput],
    dry_run: bool = False,
) -> SubmissionResultValues:
    """Create a multi-source/-target representation map."""
    try:
        client.get_multi_representation_map(agency, representation_map_id, version)
    except NotFound:
        pass
    else:
        raise ValueError(
            f"MultiRepresentationMap '{agency}:{representation_map_id}({version})' "
            "already exists; use update_multi_representation_map instead."
        )

    artefact = MultiRepresentationMap(
        id=representation_map_id,
        agency=agency,
        version=version,
        name=name,
        description=description,
        source=[_resolve_ref(source) for source in sources],
        target=[_resolve_ref(target) for target in targets],
        maps=[_multi_value_map_from_dict(value_map) for value_map in value_maps],
    )
    return client.submit(artefact, dry_run=dry_run).to_dict()


def update_multi_representation_map(
    client: FmrClient,
    agency: str,
    representation_map_id: str,
    version: str,
    add_value_maps: Sequence[MultiValueMapInput] | None = None,
    modify_value_maps: Sequence[MultiValueMapInput] | None = None,
    remove_value_maps: list[list[str]] | None = None,
    dry_run: bool = False,
) -> SubmissionResultValues:
    """Add, replace, and remove multi-value maps by their source tuple."""
    try:
        current = client.get_multi_representation_map(
            agency, representation_map_id, version
        )
    except NotFound as exc:
        raise ValueError(
            f"MultiRepresentationMap '{agency}:{representation_map_id}({version})' "
            "does not exist; use create_multi_representation_map to create it."
        ) from exc

    existing_sources = {tuple(value_map.source) for value_map in current.maps}
    if any(
        not isinstance(value_map, dict)
        for value_map in [*(add_value_maps or []), *(modify_value_maps or [])]
    ):
        raise ValueError("Each added or modified multi-value map must be a dictionary.")
    add_sources = [
        _multi_source_key(value_map.get("source", ()))
        for value_map in (add_value_maps or [])
    ]
    modify_sources = [
        _multi_source_key(value_map.get("source", ()))
        for value_map in (modify_value_maps or [])
    ]
    remove_sources = [_multi_source_key(source) for source in (remove_value_maps or [])]
    for source_values in [*add_sources, *modify_sources, *remove_sources]:
        if not source_values or not all(
            isinstance(value, str) and value for value in source_values
        ):
            raise ValueError("Multi-value map source values must be non-empty strings.")

    duplicate_adds = set(add_sources) & existing_sources
    duplicate_adds.update(
        source for source in add_sources if add_sources.count(source) > 1
    )
    if duplicate_adds:
        raise ValueError(
            f"Multi-value map source(s) {sorted(duplicate_adds)} already exist in "
            f"'{agency}:{representation_map_id}({version})'; use modify_value_maps instead."
        )
    missing = (set(modify_sources) | set(remove_sources)) - existing_sources
    if missing:
        raise ValueError(
            f"Cannot modify or remove non-existent multi-value map source(s) "
            f"{sorted(missing)} in '{agency}:{representation_map_id}({version})'."
        )
    if len(modify_sources) != len(set(modify_sources)) or len(remove_sources) != len(
        set(remove_sources)
    ):
        raise ValueError(
            "A multi-value map source may only be modified or removed once."
        )
    if set(modify_sources) & set(remove_sources):
        raise ValueError(
            "A multi-value map cannot be modified and removed in the same update."
        )

    modifications = {
        tuple(value_map["source"]): _multi_value_map_from_dict(value_map)
        for value_map in (modify_value_maps or [])
    }
    merged_maps = [
        modifications.get(tuple(value_map.source), value_map)
        for value_map in current.maps
        if tuple(value_map.source) not in remove_sources
    ]
    merged_maps.extend(
        _multi_value_map_from_dict(value_map) for value_map in (add_value_maps or [])
    )
    updated = MultiRepresentationMap(
        id=current.id,
        agency=current.agency,
        version=current.version,
        name=current.name,
        description=current.description,
        source=current.source,
        target=current.target,
        maps=merged_maps,
    )
    return client.submit(updated, dry_run=dry_run).to_dict()
