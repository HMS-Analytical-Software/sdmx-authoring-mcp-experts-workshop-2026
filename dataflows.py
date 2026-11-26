"""Tool implementations for creating and inspecting FMR dataflows."""

from __future__ import annotations

import urn
from fmr_client import FmrClient
from json_types import ArtefactReference, SubmissionResultValues
from pysdmx.errors import NotFound
from pysdmx.model import Component, Dataflow

_ROLE_NAMES = {"D": "dimension", "A": "attribute", "M": "measure"}


def _dataflow_to_dict(dataflow: Dataflow) -> dict:
    agency = dataflow.agency
    return {
        "id": dataflow.id,
        "agency": getattr(agency, "id", agency),
        "version": dataflow.version,
        "name": dataflow.name,
        "description": dataflow.description,
    }


def _component_to_dict(component: Component) -> dict:
    role = component.role.value if hasattr(component.role, "value") else component.role
    return {
        "id": component.id,
        "role": _ROLE_NAMES[role],
        "required": component.required,
        "data_type": component.dtype.value if component.dtype else None,
        "codelist": component.enum_ref,
    }


def list_dataflows(client: FmrClient, agency: str) -> list[dict]:
    """List all dataflows maintained by ``agency``."""
    return [_dataflow_to_dict(dataflow) for dataflow in client.list_dataflows(agency)]


def get_dataflow_structure(
    client: FmrClient, agency: str, dataflow_id: str, version: str = "~"
) -> dict:
    """Return a dataflow and its resolved components."""
    try:
        info = client.get_dataflow_structure(agency, dataflow_id, version)
    except NotFound as exc:
        raise ValueError(
            f"Dataflow '{agency}:{dataflow_id}({version})' not found."
        ) from exc
    agency_id = info.agency.id if hasattr(info.agency, "id") else str(info.agency)
    return {
        "id": info.id,
        "agency": agency_id,
        "version": info.version,
        "name": info.name,
        "description": info.description,
        "components": [_component_to_dict(component) for component in info.components],
    }


def create_dataflow(
    client: FmrClient,
    agency: str,
    dataflow_id: str,
    version: str,
    name: str,
    description: str | None,
    data_structure: ArtefactReference,
    dry_run: bool = False,
) -> SubmissionResultValues:
    """Create a dataflow referencing an existing data structure."""
    try:
        existing = client.get_dataflows(agency, dataflow_id, version)
    except NotFound:
        existing = []
    if existing:
        raise ValueError(
            f"Dataflow '{agency}:{dataflow_id}({version})' already exists; "
            "use a new version to create another."
        )

    if isinstance(data_structure, str) and data_structure:
        structure_ref = urn.expand_urn(data_structure, "DataStructure")
    elif isinstance(data_structure, dict):
        try:
            coordinates = (
                data_structure["agency"],
                data_structure["id"],
                data_structure["version"],
            )
            if not all(isinstance(value, str) and value for value in coordinates):
                raise ValueError(
                    "Data structure agency, id, and version must be non-empty strings."
                )
            structure_ref = urn.build_urn(
                "DataStructure",
                *coordinates,
            )
            structure_ref = urn.expand_urn(structure_ref, "DataStructure")
        except KeyError as exc:
            raise ValueError(
                "A data structure reference requires agency, id, and version."
            ) from exc
    else:
        raise ValueError("A data structure reference must be a URN or coordinate dict.")

    dataflow = Dataflow(
        id=dataflow_id,
        agency=agency,
        version=version,
        name=name,
        description=description,
        structure=structure_ref,
    )
    return client.submit(dataflow, dry_run=dry_run).to_dict()
