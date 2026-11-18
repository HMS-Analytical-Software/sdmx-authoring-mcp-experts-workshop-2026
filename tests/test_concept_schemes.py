"""Behavioral tests for concept scheme creation and updates against a live FMR."""

import uuid

import concept_schemes
import pytest
from pysdmx.errors import NotFound

AGENCY = "BIS"


def _new_concept_scheme_id() -> str:
    return f"TEST_CS_{uuid.uuid4().hex[:8].upper()}"


def test_create_update_concept_scheme_workflow(fmr_client):
    """Create, duplicate-reject, and in-place update a concept scheme."""
    concept_scheme_id = _new_concept_scheme_id()
    created = concept_schemes.create_concept_scheme(
        fmr_client,
        AGENCY,
        concept_scheme_id,
        "1.0",
        "MCP test concept scheme",
        concepts=[
            {"id": "PLAIN", "name": "Plain concept"},
            {"id": "TYPED", "name": "Typed concept", "data_type": "String"},
        ],
    )
    assert created["success"], created["message"]

    fetched = concept_schemes.get_concept_scheme(
        fmr_client, AGENCY, concept_scheme_id, "1.0"
    )
    concepts_by_id = {concept["id"]: concept for concept in fetched["concepts"]}
    # pysdmx/FMR normalizes an omitted concept dtype to the SDMX default String.
    assert concepts_by_id["PLAIN"]["data_type"] == "String"
    assert concepts_by_id["TYPED"]["data_type"] == "String"

    listed = concept_schemes.list_concept_schemes(fmr_client, AGENCY)
    assert any(scheme["id"] == concept_scheme_id for scheme in listed)

    with pytest.raises(ValueError, match="already exists"):
        concept_schemes.create_concept_scheme(
            fmr_client, AGENCY, concept_scheme_id, "1.0", "duplicate"
        )

    updated = concept_schemes.update_concept_scheme(
        fmr_client,
        AGENCY,
        concept_scheme_id,
        "1.0",
        add_concepts=[{"id": "ADDED", "name": "Added concept"}],
        modify_concepts=[{"id": "TYPED", "name": "Updated typed concept"}],
    )
    assert updated["success"], updated["message"]

    fetched = concept_schemes.get_concept_scheme(
        fmr_client, AGENCY, concept_scheme_id, "1.0"
    )
    concepts_by_id = {concept["id"]: concept for concept in fetched["concepts"]}
    assert concepts_by_id["TYPED"]["name"] == "Updated typed concept"
    assert concepts_by_id["TYPED"]["data_type"] == "String"
    assert concepts_by_id["ADDED"]["name"] == "Added concept"

    with pytest.raises(ValueError, match="already exist"):
        concept_schemes.update_concept_scheme(
            fmr_client,
            AGENCY,
            concept_scheme_id,
            "1.0",
            add_concepts=[{"id": "PLAIN", "name": "Duplicate"}],
        )

    with pytest.raises(ValueError, match="non-existent"):
        concept_schemes.update_concept_scheme(
            fmr_client,
            AGENCY,
            concept_scheme_id,
            "1.0",
            modify_concepts=[{"id": "MISSING", "name": "Missing"}],
        )

    with pytest.raises(ValueError, match="only be modified once"):
        concept_schemes.update_concept_scheme(
            fmr_client,
            AGENCY,
            concept_scheme_id,
            "1.0",
            modify_concepts=[
                {"id": "TYPED", "name": "First update"},
                {"id": "TYPED", "name": "Second update"},
            ],
        )

    with pytest.raises(ValueError, match="does not exist"):
        concept_schemes.update_concept_scheme(
            fmr_client,
            AGENCY,
            "NO_SUCH_CONCEPT_SCHEME",
            "1.0",
            add_concepts=[{"id": "A", "name": "A"}],
        )


def test_create_concept_scheme_rejects_malformed_and_duplicate_concepts(fmr_client):
    scheme_id = _new_concept_scheme_id()
    with pytest.raises(ValueError, match="dictionary"):
        concept_schemes.create_concept_scheme(
            fmr_client, AGENCY, scheme_id, "1.0", "invalid", concepts=["not-a-dict"]
        )
    with pytest.raises(ValueError, match="unique ids"):
        concept_schemes.create_concept_scheme(
            fmr_client,
            AGENCY,
            scheme_id,
            "1.0",
            "duplicate concepts",
            concepts=[{"id": "DUP", "name": "First"}, {"id": "DUP", "name": "Second"}],
        )


def test_concept_facets_round_trip_as_iso_values():
    concept = concept_schemes._concept_from_dict(
        {
            "id": "TIME",
            "name": "Time",
            "facets": {"min_length": 1, "start_time": "2020-01-01T00:00:00"},
        }
    )
    values = concept_schemes._concept_to_dict(concept)
    assert values["facets"]["min_length"] == 1
    assert values["facets"]["start_time"] == "2020-01-01T00:00:00"


def test_concept_scheme_dry_runs_do_not_mutate_registry(fmr_client):
    """Dry-run create and update previews must not change the registry."""
    concept_scheme_id = _new_concept_scheme_id()
    create_result = concept_schemes.create_concept_scheme(
        fmr_client,
        AGENCY,
        concept_scheme_id,
        "1.0",
        "dry run concept scheme",
        concepts=[{"id": "A", "name": "Alpha"}],
        dry_run=True,
    )
    assert create_result["success"]
    assert create_result["dry_run"]
    with pytest.raises(NotFound):
        fmr_client.get_concept_scheme(AGENCY, concept_scheme_id, "1.0")

    concept_schemes.create_concept_scheme(
        fmr_client,
        AGENCY,
        concept_scheme_id,
        "1.0",
        "dry run concept scheme",
        concepts=[{"id": "A", "name": "Alpha"}],
    )
    update_result = concept_schemes.update_concept_scheme(
        fmr_client,
        AGENCY,
        concept_scheme_id,
        "1.0",
        add_concepts=[{"id": "B", "name": "Beta"}],
        dry_run=True,
    )
    assert update_result["success"]
    assert update_result["dry_run"]

    fetched = concept_schemes.get_concept_scheme(
        fmr_client, AGENCY, concept_scheme_id, "1.0"
    )
    assert [concept["id"] for concept in fetched["concepts"]] == ["A"]
