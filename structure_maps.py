"""Tool implementations for creating/updating/reading FMR structure maps."""

from __future__ import annotations

import urn
from fmr_client import FmrClient
from pysdmx.errors import NotFound
from pysdmx.model import (
    ComponentMap,
    DatePatternMap,
    FixedValueMap,
    ImplicitComponentMap,
    MultiComponentMap,
    StructureMap,
)


def _resolve_structure_ref(value: dict | str) -> str:
    if isinstance(value, str) and value:
        return urn.expand_urn(value)
    if not isinstance(value, dict):
        raise ValueError("A structure reference must be a URN or coordinate dict.")
    structure_type = value.get("type")
    if not isinstance(structure_type, str) or structure_type not in {
        "dataflow",
        "datastructure",
    }:
        raise ValueError(
            "Structure reference type must be 'dataflow' or 'datastructure'."
        )
    try:
        agency, id_, version = value["agency"], value["id"], value["version"]
    except KeyError as exc:
        raise ValueError(
            "A structure reference requires agency, id, and version."
        ) from exc
    if not all(isinstance(item, str) and item for item in (agency, id_, version)):
        raise ValueError(
            "Structure reference agency, id, and version must be non-empty."
        )
    sdmx_class = "Dataflow" if structure_type == "dataflow" else "DataStructure"
    return urn.expand_urn(urn.build_urn(sdmx_class, agency, id_, version))


def _resolve_representation_map_ref(value: object) -> str:
    if isinstance(value, str) and value:
        return urn.expand_urn(value, "RepresentationMap")
    if not isinstance(value, dict):
        raise ValueError(
            "A representation map reference must be a URN or coordinate dict."
        )
    try:
        agency, id_, version = value["agency"], value["id"], value["version"]
    except KeyError as exc:
        raise ValueError(
            "A representation map reference requires agency, id, and version."
        ) from exc
    if not all(isinstance(item, str) and item for item in (agency, id_, version)):
        raise ValueError(
            "Representation map agency, id, and version must be non-empty."
        )
    return urn.expand_urn(
        urn.build_urn("RepresentationMap", agency, id_, version),
        "RepresentationMap",
    )


def _required_string(values: dict, key: str) -> str:
    value = values.get(key)
    if not isinstance(value, str) or not value:
        raise ValueError(f"Map rule '{key}' must be a non-empty string.")
    return value


def _rule_representation_map_ref(values: dict) -> str:
    context = (
        f"{values['type']!r} rule from {values.get('source')!r} "
        f"to {values.get('target')!r}"
    )
    if values.get("representation_map") is None:
        guidance = (
            " Use type='implicit' for a direct copy without value conversion."
            if values["type"] == "component"
            else ""
        )
        raise ValueError(
            f"The {context} requires 'representation_map' "
            f"(a URN or coordinate dict).{guidance}"
        )
    try:
        return _resolve_representation_map_ref(values["representation_map"])
    except ValueError as exc:
        raise ValueError(f"Invalid 'representation_map' in {context}: {exc}") from exc


def _dict_to_map_rule(values: dict):
    if not isinstance(values, dict):
        raise ValueError("Each structure map rule must be a dictionary.")
    rule_type = values.get("type")
    if rule_type == "component":
        return ComponentMap(
            source=_required_string(values, "source"),
            target=_required_string(values, "target"),
            values=_rule_representation_map_ref(values),
        )
    if rule_type == "multi_component":
        source = values.get("source")
        target = values.get("target")
        if (
            not isinstance(source, (list, tuple))
            or not source
            or not all(isinstance(value, str) and value for value in source)
        ):
            raise ValueError("Multi-component source must be a non-empty string list.")
        if (
            not isinstance(target, (list, tuple))
            or not target
            or not all(isinstance(value, str) and value for value in target)
        ):
            raise ValueError("Multi-component target must be a non-empty string list.")
        return MultiComponentMap(
            source=list(source),
            target=list(target),
            values=_rule_representation_map_ref(values),
        )
    if rule_type == "fixed_value":
        target = _required_string(values, "target")
        if "value" not in values:
            raise ValueError("A fixed-value rule requires a 'value'.")
        located_in = values.get("located_in", "target")
        if not isinstance(located_in, str) or located_in not in {"source", "target"}:
            raise ValueError("'located_in' must be 'source' or 'target'.")
        return FixedValueMap(
            target=target,
            value=values["value"],
            located_in=located_in,
        )
    if rule_type == "implicit":
        return ImplicitComponentMap(
            source=_required_string(values, "source"),
            target=_required_string(values, "target"),
        )
    if rule_type == "date_pattern":
        pattern_type = values.get("pattern_type", "fixed")
        if not isinstance(pattern_type, str) or pattern_type not in {
            "fixed",
            "variable",
        }:
            raise ValueError("'pattern_type' must be 'fixed' or 'variable'.")
        resolve_period = values.get("resolve_period")
        if resolve_period is not None and not isinstance(resolve_period, str):
            raise ValueError(
                "'resolve_period' must be startOfPeriod, endOfPeriod, or midPeriod."
            )
        if resolve_period not in {
            None,
            "startOfPeriod",
            "endOfPeriod",
            "midPeriod",
        }:
            raise ValueError(
                "'resolve_period' must be startOfPeriod, endOfPeriod, or midPeriod."
            )
        return DatePatternMap(
            source=_required_string(values, "source"),
            target=_required_string(values, "target"),
            pattern=_required_string(values, "pattern"),
            frequency=_required_string(values, "frequency"),
            id=values.get("id"),
            locale=values.get("locale", "en"),
            pattern_type=pattern_type,
            resolve_period=resolve_period,
        )
    raise ValueError(f"Unknown map rule type: {rule_type!r}")


def _representation_map_ref_to_string(value) -> str:
    if isinstance(value, str):
        return value
    short_urn = getattr(value, "short_urn", None)
    if isinstance(short_urn, str) and short_urn:
        return short_urn
    try:
        return urn.build_urn("RepresentationMap", value.agency, value.id, value.version)
    except AttributeError as exc:
        raise ValueError(
            "Map rule representation reference is not a maintainable map."
        ) from exc


def _map_rule_to_dict(rule) -> dict:
    if isinstance(rule, ComponentMap):
        return {
            "type": "component",
            "source": rule.source,
            "target": rule.target,
            "representation_map": _representation_map_ref_to_string(rule.values),
        }
    if isinstance(rule, MultiComponentMap):
        return {
            "type": "multi_component",
            "source": list(rule.source),
            "target": list(rule.target),
            "representation_map": _representation_map_ref_to_string(rule.values),
        }
    if isinstance(rule, FixedValueMap):
        return {
            "type": "fixed_value",
            "target": rule.target,
            "value": rule.value,
            "located_in": rule.located_in,
        }
    if isinstance(rule, ImplicitComponentMap):
        return {
            "type": "implicit",
            "source": rule.source,
            "target": rule.target,
        }
    if isinstance(rule, DatePatternMap):
        return {
            "type": "date_pattern",
            "source": rule.source,
            "target": rule.target,
            "pattern": rule.pattern,
            "frequency": rule.frequency,
            "id": rule.id,
            "locale": rule.locale,
            "pattern_type": rule.pattern_type,
            "resolve_period": rule.resolve_period,
        }
    raise ValueError(f"Unsupported structure map rule: {type(rule).__name__}.")


def _ordered_map_rules(rules: list) -> list:
    # FMR rejects fixed-value rules before other rules, so submissions move them last.
    return [rule for rule in rules if not isinstance(rule, FixedValueMap)] + [
        rule for rule in rules if isinstance(rule, FixedValueMap)
    ]


def _structure_map_to_dict(structure_map: StructureMap) -> dict:
    return {
        "id": structure_map.id,
        "agency": (
            structure_map.agency.id
            if hasattr(structure_map.agency, "id")
            else structure_map.agency
        ),
        "version": structure_map.version,
        "name": structure_map.name,
        "description": structure_map.description,
        "source": structure_map.source,
        "target": structure_map.target,
        "maps": [_map_rule_to_dict(rule) for rule in structure_map.maps],
    }


def _target_key(target: str | list[str] | tuple[str, ...]) -> str:
    if isinstance(target, (list, tuple)):
        return str(list(target))
    return target


def _map_target_key(values: dict) -> str:
    if not isinstance(values, dict):
        raise ValueError("Each structure map rule must be a dictionary.")
    rule_type = values.get("type")
    if rule_type not in (
        "component",
        "multi_component",
        "fixed_value",
        "implicit",
        "date_pattern",
    ):
        raise ValueError(f"Unknown map rule type: {rule_type!r}")
    target = values.get("target")
    if rule_type == "multi_component":
        if (
            not isinstance(target, (list, tuple))
            or not target
            or not all(isinstance(value, str) and value for value in target)
        ):
            raise ValueError("Multi-component target must be a non-empty string list.")
        return _target_key(target)
    if not isinstance(target, str) or not target:
        raise ValueError("Map rule target must be a non-empty string.")
    return str(target)


def list_structure_maps(client: FmrClient, agency: str) -> list[dict]:
    """List all structure maps maintained by ``agency``."""
    return [
        _structure_map_to_dict(structure_map)
        for structure_map in client.list_structure_maps(agency)
    ]


def get_structure_map(
    client: FmrClient, agency: str, structure_map_id: str, version: str = "~"
) -> dict:
    """Return one structure map; FMR returns fixed-value rules after other rules."""
    try:
        structure_map = client.get_structure_map(agency, structure_map_id, version)
    except NotFound as exc:
        raise ValueError(
            f"StructureMap '{agency}:{structure_map_id}({version})' not found."
        ) from exc
    return _structure_map_to_dict(structure_map)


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
) -> dict:
    """Create a structure map linking source and target structures."""
    try:
        client.get_structure_map(agency, structure_map_id, version)
    except NotFound:
        pass
    else:
        raise ValueError(
            f"StructureMap '{agency}:{structure_map_id}({version})' already exists; "
            "use update_structure_map instead."
        )

    converted_rules = [_dict_to_map_rule(rule) for rule in maps]
    map_targets = [_target_key(rule.target) for rule in converted_rules]
    if len(map_targets) != len(set(map_targets)):
        raise ValueError("Structure map rules must have unique targets.")

    structure_map = StructureMap(
        id=structure_map_id,
        agency=agency,
        version=version,
        name=name,
        description=description,
        source=_resolve_structure_ref(source_structure),
        target=_resolve_structure_ref(target_structure),
        maps=_ordered_map_rules(converted_rules),
    )
    return client.submit(structure_map, dry_run=dry_run).to_dict()


def update_structure_map(
    client: FmrClient,
    agency: str,
    structure_map_id: str,
    version: str,
    add_maps: list[dict] | None = None,
    modify_maps: list[dict] | None = None,
    remove_map_targets: list[str] | None = None,
    dry_run: bool = False,
) -> dict:
    """Add, replace, and remove structure map rules by target."""
    try:
        current = client.get_structure_map(agency, structure_map_id, version)
    except NotFound as exc:
        raise ValueError(
            f"StructureMap '{agency}:{structure_map_id}({version})' does not exist; "
            "use create_structure_map to create it."
        ) from exc

    existing_targets = {_target_key(rule.target) for rule in current.maps}
    add_targets = [_map_target_key(rule) for rule in (add_maps or [])]
    modify_targets = [_map_target_key(rule) for rule in (modify_maps or [])]
    remove_targets = remove_map_targets or []
    if any(not isinstance(target, str) or not target for target in remove_targets):
        raise ValueError("Removed map targets must be non-empty strings.")

    duplicate_adds = set(add_targets) & existing_targets
    duplicate_adds.update(
        target for target in add_targets if add_targets.count(target) > 1
    )
    if duplicate_adds:
        raise ValueError(
            f"Map rule target(s) {sorted(duplicate_adds)} already exist in "
            f"'{agency}:{structure_map_id}({version})'; use modify_maps instead."
        )
    missing = (set(modify_targets) | set(remove_targets)) - existing_targets
    if missing:
        raise ValueError(
            f"Cannot modify or remove non-existent map target(s) {sorted(missing)} in "
            f"'{agency}:{structure_map_id}({version})'."
        )
    if len(modify_targets) != len(set(modify_targets)) or len(remove_targets) != len(
        set(remove_targets)
    ):
        raise ValueError("A map target may only be modified or removed once.")
    if set(modify_targets) & set(remove_targets):
        raise ValueError(
            "A map target cannot be modified and removed in the same update."
        )

    modifications = {
        _map_target_key(rule): _dict_to_map_rule(rule) for rule in (modify_maps or [])
    }
    removals = set(remove_targets)
    merged_maps = [
        modifications.get(
            _target_key(rule.target),
            _dict_to_map_rule(_map_rule_to_dict(rule)),
        )
        for rule in current.maps
        if _target_key(rule.target) not in removals
    ]
    merged_maps.extend(_dict_to_map_rule(rule) for rule in (add_maps or []))
    updated = StructureMap(
        id=current.id,
        agency=current.agency,
        version=current.version,
        name=current.name,
        description=current.description,
        source=current.source,
        target=current.target,
        maps=_ordered_map_rules(merged_maps),
    )
    return client.submit(updated, dry_run=dry_run).to_dict()
