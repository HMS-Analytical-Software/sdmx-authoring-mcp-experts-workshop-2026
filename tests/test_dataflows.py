"""Behavioral tests for dataflow creation and structure inspection against a live FMR."""

import uuid

import codelists
import concept_schemes
import data_structures
import dataflows
import pytest

AGENCY = "BIS"


def _new_id(prefix: str) -> str:
    return f"TEST_{prefix}_{uuid.uuid4().hex[:8].upper()}"


def _create_data_structure(fmr_client) -> str:
    concept_scheme_id = _new_id("DF_CS")
    codelist_id = _new_id("DF_CL")
    data_structure_id = _new_id("DF_DSD")
    codelists.create_codelist(
        fmr_client,
        AGENCY,
        codelist_id,
        "1.0",
        "Dataflow test codelist",
        codes=[{"id": "A", "name": "Alpha"}, {"id": "B", "name": "Beta"}],
    )
    concept_schemes.create_concept_scheme(
        fmr_client,
        AGENCY,
        concept_scheme_id,
        "1.0",
        "Dataflow test concepts",
        concepts=[
            {"id": "FREQ", "name": "Frequency"},
            {"id": "OBS_VALUE", "name": "Observation value", "data_type": "Decimal"},
        ],
    )
    data_structures.create_data_structure(
        fmr_client,
        AGENCY,
        data_structure_id,
        "1.0",
        "Dataflow test structure",
        None,
        [
            {
                "id": "FREQ",
                "role": "dimension",
                "required": True,
                "concept_scheme": {
                    "agency": AGENCY,
                    "id": concept_scheme_id,
                    "version": "1.0",
                },
                "concept_id": "FREQ",
                "codelist": {
                    "agency": AGENCY,
                    "id": codelist_id,
                    "version": "1.0",
                },
            },
            {
                "id": "OBS_VALUE",
                "role": "measure",
                "required": True,
                "concept_scheme": {
                    "agency": AGENCY,
                    "id": concept_scheme_id,
                    "version": "1.0",
                },
                "concept_id": "OBS_VALUE",
            },
        ],
    )
    return data_structure_id


def test_dataflow_workflow(fmr_client):
    """Create, list, and inspect a dataflow referencing a test DSD."""
    data_structure_id = _create_data_structure(fmr_client)
    dataflow_id = _new_id("DF")
    created = dataflows.create_dataflow(
        fmr_client,
        AGENCY,
        dataflow_id,
        "1.0",
        "MCP test dataflow",
        None,
        {
            "agency": AGENCY,
            "id": data_structure_id,
            "version": "1.0",
        },
    )
    assert created["success"], created["message"]

    listed = dataflows.list_dataflows(fmr_client, AGENCY)
    assert any(dataflow["id"] == dataflow_id for dataflow in listed)
    structure = dataflows.get_dataflow_structure(fmr_client, AGENCY, dataflow_id, "1.0")
    components_by_id = {
        component["id"]: component for component in structure["components"]
    }
    assert set(components_by_id) == {"FREQ", "OBS_VALUE"}
    assert components_by_id["FREQ"]["role"] == "dimension"
    assert components_by_id["OBS_VALUE"]["role"] == "measure"

    with pytest.raises(ValueError, match="already exists"):
        dataflows.create_dataflow(
            fmr_client,
            AGENCY,
            dataflow_id,
            "1.0",
            "duplicate",
            None,
            f"DataStructure={AGENCY}:{data_structure_id}(1.0)",
        )


def test_dataflow_dry_run_does_not_mutate_registry(fmr_client):
    """A dry-run dataflow creation must not appear in the registry."""
    data_structure_id = _create_data_structure(fmr_client)
    dataflow_id = _new_id("DF_DRY")
    result = dataflows.create_dataflow(
        fmr_client,
        AGENCY,
        dataflow_id,
        "1.0",
        "Dry-run dataflow",
        None,
        f"DataStructure={AGENCY}:{data_structure_id}(1.0)",
        dry_run=True,
    )
    assert result["success"]
    assert result["dry_run"]
    assert fmr_client.get_dataflows(AGENCY, dataflow_id, "1.0") == []


def test_listing_empty_agency_returns_empty_lists(fmr_client):
    empty_agency = _new_id("EMPTY_AGENCY")
    assert dataflows.list_dataflows(fmr_client, empty_agency) == []
    assert data_structures.list_data_structures(fmr_client, empty_agency) == []
