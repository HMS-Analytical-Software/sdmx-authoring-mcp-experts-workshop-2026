"""Behavioral tests for data structure creation and updates against a live FMR."""

import uuid
from typing import cast

import codelists
import concept_schemes
import data_structures
import pytest
from fmr_client import FmrClient, SubmissionResult
from pysdmx.errors import NotFound
from pysdmx.model import Component, Components, Concept, DataStructureDefinition, Role

AGENCY = "BIS"


def _new_id(prefix: str) -> str:
    return f"TEST_{prefix}_{uuid.uuid4().hex[:8].upper()}"


def _create_references(fmr_client) -> tuple[str, str]:
    concept_scheme_id = _new_id("CS")
    codelist_id = _new_id("CL")
    codelists.create_codelist(
        fmr_client,
        AGENCY,
        codelist_id,
        "1.0",
        "DSD test codelist",
        codes=[{"id": "A", "name": "Alpha"}, {"id": "B", "name": "Beta"}],
    )
    concept_schemes.create_concept_scheme(
        fmr_client,
        AGENCY,
        concept_scheme_id,
        "1.0",
        "DSD test concepts",
        concepts=[
            {"id": "FREQ", "name": "Frequency"},
            {"id": "OBS_VALUE", "name": "Observation value", "data_type": "Decimal"},
            {"id": "UNIT", "name": "Unit"},
            {"id": "STATUS", "name": "Status"},
        ],
    )
    return concept_scheme_id, codelist_id


def _component(
    concept_scheme_id: str,
    component_id: str,
    role: str,
    *,
    concept_id: str | None = None,
    codelist_id: str | None = None,
    required: bool = True,
    attachment_level: str | None = None,
    raw_scheme_urn: bool = False,
    raw_codelist_urn: bool = False,
) -> dict:
    scheme_ref = (
        f"ConceptScheme={AGENCY}:{concept_scheme_id}(1.0)"
        if raw_scheme_urn
        else {"agency": AGENCY, "id": concept_scheme_id, "version": "1.0"}
    )
    component = {
        "id": component_id,
        "role": role,
        "required": required,
        "concept_scheme": scheme_ref,
        "concept_id": concept_id or component_id,
    }
    if codelist_id:
        component["codelist"] = (
            f"Codelist={AGENCY}:{codelist_id}(1.0)"
            if raw_codelist_urn
            else {
                "agency": AGENCY,
                "id": codelist_id,
                "version": "1.0",
            }
        )
    if attachment_level is not None:
        component["attachment_level"] = attachment_level
    return component


def _initial_components(concept_scheme_id: str, codelist_id: str) -> list[dict]:
    return [
        _component(
            concept_scheme_id,
            "FREQ",
            "dimension",
            codelist_id=codelist_id,
        ),
        _component(
            concept_scheme_id,
            "OBS_VALUE",
            "measure",
            codelist_id=codelist_id,
            raw_scheme_urn=True,
            raw_codelist_urn=True,
        ),
        _component(
            concept_scheme_id,
            "UNIT",
            "attribute",
            attachment_level="O",
        ),
    ]


def test_component_references_and_attachment_validation():
    """Build references without embedding and reject invalid role combinations."""
    component = data_structures._dict_to_component(
        {
            "id": "FREQ",
            "role": "dimension",
            "required": True,
            "concept_scheme": (
                f"urn:sdmx:org.sdmx.infomodel.conceptscheme."
                f"ConceptScheme={AGENCY}:TEST_CS(1.0)"
            ),
            "concept_id": "FREQ",
            "codelist": f"Codelist={AGENCY}:TEST_CL(1.0)",
        }
    )
    serialized = data_structures._component_to_dict(component)
    assert component.concept.item_id == "FREQ"
    assert component.local_enum_ref == (
        f"urn:sdmx:org.sdmx.infomodel.codelist.Codelist={AGENCY}:TEST_CL(1.0)"
    )
    assert serialized["concept_scheme"]["id"] == "TEST_CS"

    detailed_component = data_structures._dict_to_component(
        {
            "id": "FREQ",
            "role": "dimension",
            "required": True,
            "concept_scheme": {"agency": AGENCY, "id": "CS", "version": "1.0"},
            "concept_id": "FREQ",
            "local_facets": {"min_length": 1},
            "name": "Frequency",
            "description": "Frequency component",
        }
    )
    detailed_dict = data_structures._component_to_dict(detailed_component)
    assert detailed_dict["local_facets"]["min_length"] == 1
    assert detailed_dict["name"] == "Frequency"
    assert detailed_dict["description"] == "Frequency component"

    invalid_components = [
        {
            "id": "FREQ",
            "role": "dimension",
            "required": True,
            "concept_scheme": {"agency": AGENCY, "id": "CS", "version": "1.0"},
            "concept_id": "FREQ",
            "attachment_level": "O",
        },
        {
            "id": "UNIT",
            "role": "attribute",
            "required": True,
            "concept_scheme": {"agency": AGENCY, "id": "CS", "version": "1.0"},
            "concept_id": "UNIT",
        },
        {
            "id": "INVALID",
            "role": "unknown",
            "required": True,
            "concept_scheme": {"agency": AGENCY, "id": "CS", "version": "1.0"},
            "concept_id": "INVALID",
        },
    ]
    for values in invalid_components:
        with pytest.raises(ValueError):
            data_structures._dict_to_component(values)


def test_partial_component_update_preserves_optional_metadata():
    component = data_structures._dict_to_component(
        {
            "id": "FREQ",
            "role": "dimension",
            "required": True,
            "concept_scheme": {"agency": AGENCY, "id": "CS", "version": "1.0"},
            "concept_id": "FREQ",
            "local_facets": {"min_length": 1},
            "name": "Frequency",
            "description": "Frequency component",
        }
    )
    attribute = data_structures._dict_to_component(
        {
            "id": "STATUS",
            "role": "attribute",
            "required": True,
            "concept_scheme": {"agency": AGENCY, "id": "CS", "version": "1.0"},
            "concept_id": "STATUS",
            "attachment_level": "O",
        }
    )
    current = DataStructureDefinition(
        id="DSD",
        agency=AGENCY,
        version="1.0",
        name="Test structure",
        description=None,
        components=Components([component, attribute]),
    )

    class FakeClient:
        def __init__(self):
            self.submitted: DataStructureDefinition | None = None

        def get_data_structure(self, agency, structure_id, version):
            return current

        def submit(self, artefact, dry_run=False):
            self.submitted = artefact
            return SubmissionResult(True, 200, "", dry_run)

    client = FakeClient()
    data_structures.update_data_structure(
        cast(FmrClient, client),
        AGENCY,
        "DSD",
        "1.0",
        modify_components=[
            {"id": "FREQ", "required": False},
            {"id": "STATUS", "role": "dimension"},
        ],
    )
    assert client.submitted is not None
    updated = client.submitted.components[0]
    assert updated.required is False
    assert updated.name == "Frequency"
    assert updated.description == "Frequency component"
    assert updated.local_facets.min_length == 1
    updated_attribute = client.submitted.components[1]
    assert updated_attribute.role == Role.DIMENSION
    assert updated_attribute.attachment_level is None


def test_partial_update_preserves_concept_without_scheme_coordinates():
    component = Component(
        id="FREQ",
        required=True,
        role=Role.DIMENSION,
        concept=Concept(id="FREQ", name="Frequency"),
    )
    current = DataStructureDefinition(
        id="DSD",
        agency=AGENCY,
        version="1.0",
        name="Test structure",
        description=None,
        components=Components([component]),
    )

    class FakeClient:
        def __init__(self):
            self.submitted: DataStructureDefinition | None = None

        def get_data_structure(self, agency, structure_id, version):
            return current

        def submit(self, artefact, dry_run=False):
            self.submitted = artefact
            return SubmissionResult(True, 200, "", dry_run)

    client = FakeClient()
    data_structures.update_data_structure(
        cast(FmrClient, client),
        AGENCY,
        "DSD",
        "1.0",
        modify_components=[{"id": "FREQ", "required": False}],
    )
    assert client.submitted is not None
    assert client.submitted.components[0].concept is component.concept


def test_create_update_data_structure_workflow(fmr_client):
    """Create, validate, and update a data structure against FMR."""
    concept_scheme_id, codelist_id = _create_references(fmr_client)
    data_structure_id = _new_id("DSD")
    components = _initial_components(concept_scheme_id, codelist_id)

    created = data_structures.create_data_structure(
        fmr_client,
        AGENCY,
        data_structure_id,
        "1.0",
        "MCP test data structure",
        None,
        components,
        groups=[{"id": "FREQ_GROUP", "dimensions": ["FREQ"]}],
    )
    assert created["success"], created["message"]

    fetched = data_structures.get_data_structure(
        fmr_client, AGENCY, data_structure_id, "1.0"
    )
    components_by_id = {
        component["id"]: component for component in fetched["components"]
    }
    assert components_by_id["FREQ"]["role"] == "dimension"
    assert components_by_id["FREQ"]["codelist"].endswith(
        f"Codelist={AGENCY}:{codelist_id}(1.0)"
    )
    assert components_by_id["OBS_VALUE"]["role"] == "measure"
    assert components_by_id["UNIT"]["attachment_level"] == "O"
    assert fetched["groups"] == [{"id": "FREQ_GROUP", "dimensions": ["FREQ"]}]
    assert any(
        dsd["id"] == data_structure_id
        for dsd in data_structures.list_data_structures(fmr_client, AGENCY)
    )

    with pytest.raises(ValueError, match="referenced by group"):
        data_structures.update_data_structure(
            fmr_client,
            AGENCY,
            data_structure_id,
            "1.0",
            remove_component_ids=["FREQ"],
        )

    with pytest.raises(ValueError, match="already exists"):
        data_structures.create_data_structure(
            fmr_client,
            AGENCY,
            data_structure_id,
            "1.0",
            "duplicate",
            None,
            components,
        )

    with pytest.raises(ValueError, match="required for attribute"):
        data_structures.create_data_structure(
            fmr_client,
            AGENCY,
            _new_id("DSD"),
            "1.0",
            "missing attribute level",
            None,
            [
                _component(
                    concept_scheme_id,
                    "UNIT",
                    "attribute",
                )
            ],
        )

    with pytest.raises(ValueError, match="only allowed for attribute"):
        data_structures.create_data_structure(
            fmr_client,
            AGENCY,
            _new_id("DSD"),
            "1.0",
            "unexpected attribute level",
            None,
            [
                _component(
                    concept_scheme_id,
                    "FREQ",
                    "dimension",
                    attachment_level="O",
                )
            ],
        )

    with pytest.raises(ValueError, match="unique ids"):
        data_structures.create_data_structure(
            fmr_client,
            AGENCY,
            _new_id("DSD"),
            "1.0",
            "duplicate components",
            None,
            [components[0], components[0]],
        )

    with pytest.raises(ValueError, match="dimensions"):
        data_structures.create_data_structure(
            fmr_client,
            AGENCY,
            _new_id("DSD"),
            "1.0",
            "group without dimensions",
            None,
            components,
            groups=[{"id": "BAD_GROUP"}],
        )

    with pytest.raises(ValueError, match="non-existent or non-dimension"):
        data_structures.create_data_structure(
            fmr_client,
            AGENCY,
            _new_id("DSD"),
            "1.0",
            "group with missing dimension",
            None,
            components,
            groups=[{"id": "BAD_GROUP", "dimensions": ["MISSING"]}],
        )

    updated = data_structures.update_data_structure(
        fmr_client,
        AGENCY,
        data_structure_id,
        "1.0",
        add_components=[_component(concept_scheme_id, "STATUS", "dimension")],
        modify_components=[{"id": "OBS_VALUE", "required": False}],
        remove_component_ids=["UNIT"],
        groups=[{"id": "STATUS_GROUP", "dimensions": ["STATUS"]}],
    )
    assert updated["success"], updated["message"]
    fetched = data_structures.get_data_structure(
        fmr_client, AGENCY, data_structure_id, "1.0"
    )
    components_by_id = {
        component["id"]: component for component in fetched["components"]
    }
    assert set(components_by_id) == {"FREQ", "OBS_VALUE", "STATUS"}
    assert not components_by_id["OBS_VALUE"]["required"]
    assert fetched["groups"] == [{"id": "STATUS_GROUP", "dimensions": ["STATUS"]}]

    with pytest.raises(ValueError, match="already exist"):
        data_structures.update_data_structure(
            fmr_client,
            AGENCY,
            data_structure_id,
            "1.0",
            add_components=[components[0]],
        )
    with pytest.raises(ValueError, match="non-existent"):
        data_structures.update_data_structure(
            fmr_client,
            AGENCY,
            data_structure_id,
            "1.0",
            modify_components=[_component(concept_scheme_id, "MISSING", "measure")],
        )
    with pytest.raises(ValueError, match="non-existent"):
        data_structures.update_data_structure(
            fmr_client,
            AGENCY,
            data_structure_id,
            "1.0",
            remove_component_ids=["MISSING"],
        )


def test_data_structure_dry_runs_do_not_mutate_registry(fmr_client):
    """Dry-run create and update previews must not change the registry."""
    concept_scheme_id, codelist_id = _create_references(fmr_client)
    data_structure_id = _new_id("DSD")
    components = _initial_components(concept_scheme_id, codelist_id)

    create_result = data_structures.create_data_structure(
        fmr_client,
        AGENCY,
        data_structure_id,
        "1.0",
        "dry run data structure",
        None,
        components,
        dry_run=True,
    )
    assert create_result["success"]
    assert create_result["dry_run"]
    with pytest.raises(NotFound):
        fmr_client.get_data_structure(AGENCY, data_structure_id, "1.0")

    data_structures.create_data_structure(
        fmr_client,
        AGENCY,
        data_structure_id,
        "1.0",
        "dry run data structure",
        None,
        components,
    )
    update_result = data_structures.update_data_structure(
        fmr_client,
        AGENCY,
        data_structure_id,
        "1.0",
        add_components=[_component(concept_scheme_id, "STATUS", "dimension")],
        dry_run=True,
    )
    assert update_result["success"]
    assert update_result["dry_run"]
    fetched = data_structures.get_data_structure(
        fmr_client, AGENCY, data_structure_id, "1.0"
    )
    assert {component["id"] for component in fetched["components"]} == {
        "FREQ",
        "OBS_VALUE",
        "UNIT",
    }
