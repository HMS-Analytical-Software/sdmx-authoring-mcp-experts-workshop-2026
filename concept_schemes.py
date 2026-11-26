"""Tool implementations for creating/updating/reading FMR concept schemes."""

from __future__ import annotations

from collections.abc import Mapping
from typing import cast

import urn
from facet_utils import facets_from_dict, facets_to_dict
from fmr_client import FmrClient
from json_types import ConceptUpdateValues, ConceptValues, SubmissionResultValues
from pysdmx.errors import NotFound
from pysdmx.model import Concept, ConceptScheme, DataType


def _concept_to_dict(concept: Concept) -> dict:
    return {
        "id": concept.id,
        "name": concept.name,
        "description": concept.description,
        "data_type": concept.dtype.value if concept.dtype else None,
        "codelist": concept.enum_ref,
        "facets": facets_to_dict(concept.facets),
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


def _concept_from_dict(
    values: Mapping[str, object], existing: Concept | None = None
) -> Concept:
    """Build a concept, retaining fields omitted by a partial update."""
    if not isinstance(values, dict):
        raise ValueError("Each concept must be a dictionary.")
    concept_id = values.get("id")
    if not concept_id:
        raise ValueError("Concept 'id' is required.")

    name = values.get("name", existing.name if existing else None)
    if not name:
        raise ValueError(f"Concept '{concept_id}' requires a name.")

    if "data_type" in values:
        data_type = (
            DataType(values["data_type"]) if values["data_type"] is not None else None
        )
    else:
        data_type = existing.dtype if existing else None

    if "codelist" in values:
        codelist = values["codelist"]
        if isinstance(codelist, dict):
            try:
                enum_ref = urn.build_urn(
                    "Codelist",
                    codelist["agency"],
                    codelist["id"],
                    codelist["version"],
                )
            except KeyError as exc:
                raise ValueError(
                    "A codelist reference requires agency, id, and version."
                ) from exc
        elif isinstance(codelist, str) and codelist:
            enum_ref = codelist
        elif codelist is None:
            enum_ref = None
        else:
            raise ValueError("A codelist reference must be a URN or coordinate dict.")
    else:
        enum_ref = existing.enum_ref if existing else None

    if "facets" in values:
        facets = facets_from_dict(
            values["facets"],
            field_name="Concept 'facets'",
            existing=existing.facets if existing else None,
        )
    else:
        facets = existing.facets if existing else None
    if isinstance(enum_ref, str):
        enum_ref = urn.expand_urn(enum_ref, "Codelist")

    return Concept(
        id=cast(str, concept_id),
        uri=existing.uri if existing else None,
        urn=existing.urn if existing else None,
        name=cast(str | None, name),
        description=cast(
            str | None,
            values.get("description", existing.description if existing else None),
        ),
        dtype=data_type,
        facets=facets,
        enum_ref=enum_ref,
        annotations=existing.annotations if existing else (),
    )


def list_concept_schemes(client: FmrClient, agency: str) -> list[dict]:
    """List all concept schemes maintained by ``agency``."""
    return [
        _concept_scheme_to_dict(scheme)
        for scheme in client.list_concept_schemes(agency)
    ]


def get_concept_scheme(
    client: FmrClient, agency: str, concept_scheme_id: str, version: str = "~"
) -> dict:
    """Return a single concept scheme. Raises ``ValueError`` if it does not exist."""
    try:
        scheme = client.get_concept_scheme(agency, concept_scheme_id, version)
    except NotFound as exc:
        raise ValueError(
            f"ConceptScheme '{agency}:{concept_scheme_id}({version})' not found."
        ) from exc
    return _concept_scheme_to_dict(scheme)


def create_concept_scheme(
    client: FmrClient,
    agency: str,
    concept_scheme_id: str,
    version: str,
    name: str,
    description: str | None = None,
    concepts: list[ConceptValues] | None = None,
    dry_run: bool = False,
) -> SubmissionResultValues:
    """Create a new concept scheme."""
    try:
        client.get_concept_scheme(agency, concept_scheme_id, version)
    except NotFound:
        pass
    else:
        raise ValueError(
            f"ConceptScheme '{agency}:{concept_scheme_id}({version})' already exists; "
            "use update_concept_scheme instead."
        )

    concept_values = concepts or []
    if any(not isinstance(concept, dict) for concept in concept_values):
        raise ValueError("Each concept must be a dictionary.")
    concept_ids = [concept.get("id") for concept in concept_values]
    if any(
        not isinstance(concept_id, str) or not concept_id for concept_id in concept_ids
    ):
        raise ValueError("Each concept must have a non-empty 'id'.")
    if len(concept_ids) != len(set(concept_ids)):
        raise ValueError("Concepts in a concept scheme must have unique ids.")

    scheme = ConceptScheme(
        id=concept_scheme_id,
        agency=agency,
        version=version,
        name=name,
        description=description,
        items=[_concept_from_dict(concept) for concept in concept_values],
    )
    return client.submit(scheme, dry_run=dry_run).to_dict()


def update_concept_scheme(
    client: FmrClient,
    agency: str,
    concept_scheme_id: str,
    version: str,
    add_concepts: list[ConceptValues] | None = None,
    modify_concepts: list[ConceptUpdateValues] | None = None,
    dry_run: bool = False,
) -> SubmissionResultValues:
    """Add and/or modify concepts in an existing concept scheme, in place."""
    try:
        current = client.get_concept_scheme(agency, concept_scheme_id, version)
    except NotFound as exc:
        raise ValueError(
            f"ConceptScheme '{agency}:{concept_scheme_id}({version})' does not exist; "
            "use create_concept_scheme to create it."
        ) from exc

    existing_by_id = {concept.id: concept for concept in current.concepts}
    concept_values = [*(add_concepts or []), *(modify_concepts or [])]
    if any(not isinstance(concept, dict) for concept in concept_values):
        raise ValueError("Each added or modified concept must be a dictionary.")
    for concept in concept_values:
        if not isinstance(concept.get("id"), str) or not concept["id"]:
            raise ValueError("Each concept must have a non-empty 'id'.")

    add_ids = [concept["id"] for concept in (add_concepts or [])]
    duplicate_add_ids = set(add_ids) & existing_by_id.keys()
    duplicate_add_ids.update(
        concept_id for concept_id in add_ids if add_ids.count(concept_id) > 1
    )
    if duplicate_add_ids:
        raise ValueError(
            f"Concept(s) {sorted(duplicate_add_ids)} already exist in "
            f"'{agency}:{concept_scheme_id}({version})'; use modify_concepts instead."
        )

    modify_ids = [concept["id"] for concept in (modify_concepts or [])]
    if len(modify_ids) != len(set(modify_ids)):
        raise ValueError("A concept may only be modified once per update.")
    missing = set(modify_ids) - existing_by_id.keys()
    if missing:
        raise ValueError(
            f"Cannot modify non-existent concept(s) {sorted(missing)} in "
            f"'{agency}:{concept_scheme_id}({version})'."
        )

    modify_by_id = {concept["id"]: concept for concept in (modify_concepts or [])}
    merged_concepts = [
        _concept_from_dict(modify_by_id[concept.id], concept)
        if concept.id in modify_by_id
        else concept
        for concept in current.concepts
    ]
    merged_concepts.extend(
        _concept_from_dict(concept) for concept in (add_concepts or [])
    )

    updated = ConceptScheme(
        id=current.id,
        agency=current.agency,
        version=current.version,
        name=current.name,
        description=current.description,
        items=merged_concepts,
    )
    return client.submit(updated, dry_run=dry_run).to_dict()
