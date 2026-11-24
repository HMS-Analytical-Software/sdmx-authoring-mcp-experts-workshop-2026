"""Behavioral tests for structure map authoring against a live FMR."""

import uuid
from typing import cast
from unittest.mock import Mock

import codelists
import concept_schemes
import data_structures
import dataflows
import pytest
import representation_maps
import structure_maps
from fmr_client import FmrClient, SubmissionResult
from pysdmx.errors import NotFound
from pysdmx.model import ImplicitComponentMap, MultiComponentMap, StructureMap

AGENCY = "BIS"


def _new_id(prefix: str) -> str:
    return f"TEST_{prefix}_{uuid.uuid4().hex[:8].upper()}"


def _build_fixture_chain(fmr_client) -> dict:
    source_codelist_id = _new_id("SM_SRC_CL")
    second_codelist_id = _new_id("SM_SRC2_CL")
    target_codelist_id = _new_id("SM_TGT_CL")
    concept_scheme_id = _new_id("SM_CS")
    source_data_structure_id = _new_id("SM_SRC_DSD")
    target_data_structure_id = _new_id("SM_TGT_DSD")
    source_dataflow_id = _new_id("SM_SRC_DF")
    target_dataflow_id = _new_id("SM_TGT_DF")
    representation_map_id = _new_id("SM_RM")
    multi_map_id = _new_id("SM_MRM")

    codelists.create_codelist(
        fmr_client,
        AGENCY,
        source_codelist_id,
        "1.0",
        "Structure map source codes",
        codes=[{"id": "A", "name": "Alpha"}, {"id": "B", "name": "Beta"}],
    )
    codelists.create_codelist(
        fmr_client,
        AGENCY,
        second_codelist_id,
        "1.0",
        "Structure map second source codes",
        codes=[{"id": "C", "name": "Charlie"}, {"id": "D", "name": "Delta"}],
    )
    codelists.create_codelist(
        fmr_client,
        AGENCY,
        target_codelist_id,
        "1.0",
        "Structure map target codes",
        codes=[{"id": "X", "name": "X-ray"}, {"id": "Y", "name": "Yankee"}],
    )
    concept_schemes.create_concept_scheme(
        fmr_client,
        AGENCY,
        concept_scheme_id,
        "1.0",
        "Structure map concepts",
        concepts=[
            {"id": concept_id, "name": concept_id}
            for concept_id in (
                "FREQ",
                "CURRENCY",
                "COUNTRY",
                "TIME_PERIOD",
                "OBS_VALUE",
                "STATUS",
                "OBS_CONF",
                "CONF_STATUS",
            )
        ],
    )
    scheme_ref = {
        "agency": AGENCY,
        "id": concept_scheme_id,
        "version": "1.0",
    }
    components = [
        {
            "id": component_id,
            "role": role,
            "required": True,
            "concept_scheme": scheme_ref,
            "concept_id": component_id,
            **(
                {
                    "codelist": {
                        "agency": AGENCY,
                        "id": codelist_id,
                        "version": "1.0",
                    }
                }
                if (
                    codelist_id := {
                        "FREQ": source_codelist_id,
                        "COUNTRY": source_codelist_id,
                        "CURRENCY": second_codelist_id,
                    }.get(component_id)
                )
                else {}
            ),
            **({"attachment_level": "O"} if role == "attribute" else {}),
        }
        for component_id, role in (
            ("FREQ", "dimension"),
            ("CURRENCY", "dimension"),
            ("COUNTRY", "dimension"),
            ("TIME_PERIOD", "dimension"),
            ("OBS_VALUE", "measure"),
            ("STATUS", "attribute"),
            ("OBS_CONF", "attribute"),
            ("CONF_STATUS", "attribute"),
        )
    ]
    target_components = [
        {
            **component,
            **(
                {
                    "codelist": {
                        "agency": AGENCY,
                        "id": target_codelist_id,
                        "version": "1.0",
                    }
                }
                if component["id"] in {"FREQ", "COUNTRY", "CURRENCY"}
                else {}
            ),
        }
        for component in components
    ]
    data_structures.create_data_structure(
        fmr_client,
        AGENCY,
        source_data_structure_id,
        "1.0",
        "Structure map source DSD",
        None,
        components,
    )
    data_structures.create_data_structure(
        fmr_client,
        AGENCY,
        target_data_structure_id,
        "1.0",
        "Structure map target DSD",
        None,
        target_components,
    )
    for dataflow_id, data_structure_id, name in (
        (source_dataflow_id, source_data_structure_id, "Structure map source flow"),
        (target_dataflow_id, target_data_structure_id, "Structure map target flow"),
    ):
        dataflows.create_dataflow(
            fmr_client,
            AGENCY,
            dataflow_id,
            "1.0",
            name,
            None,
            {
                "agency": AGENCY,
                "id": data_structure_id,
                "version": "1.0",
            },
        )
    representation_maps.create_representation_map(
        fmr_client,
        AGENCY,
        representation_map_id,
        "1.0",
        "Structure map value map",
        None,
        {"agency": AGENCY, "id": source_codelist_id, "version": "1.0"},
        {"agency": AGENCY, "id": target_codelist_id, "version": "1.0"},
        [{"source": "A", "target": "X"}],
    )
    representation_maps.create_multi_representation_map(
        fmr_client,
        AGENCY,
        multi_map_id,
        "1.0",
        "Structure map multi value map",
        None,
        [
            {"agency": AGENCY, "id": source_codelist_id, "version": "1.0"},
            {"agency": AGENCY, "id": second_codelist_id, "version": "1.0"},
        ],
        [{"agency": AGENCY, "id": target_codelist_id, "version": "1.0"}],
        [{"source": ["A", "C"], "target": ["X"]}],
    )
    return {
        "source_dataflow_id": source_dataflow_id,
        "target_dataflow_id": target_dataflow_id,
        "representation_map_id": representation_map_id,
        "multi_map_id": multi_map_id,
    }


def _initial_rules(fixture: dict) -> list[dict]:
    return [
        {
            "type": "component",
            "source": "FREQ",
            "target": "FREQ",
            "representation_map": {
                "agency": AGENCY,
                "id": fixture["representation_map_id"],
                "version": "1.0",
            },
        },
        {
            "type": "multi_component",
            "source": ["COUNTRY", "CURRENCY"],
            "target": ["CURRENCY"],
            "representation_map": {
                "agency": AGENCY,
                "id": fixture["multi_map_id"],
                "version": "1.0",
            },
        },
        {
            "type": "fixed_value",
            "target": "STATUS",
            "value": "F",
            "located_in": "target",
        },
        {"type": "implicit", "source": "OBS_CONF", "target": "CONF_STATUS"},
        {
            "type": "date_pattern",
            "source": "TIME_PERIOD",
            "target": "TIME_PERIOD",
            "pattern": "MMM yy",
            "frequency": "M",
        },
    ]


def test_structure_map_workflow(fmr_client):
    """Create, read, and update a structure map containing all rule types."""
    fixture = _build_fixture_chain(fmr_client)
    map_id = _new_id("SM")
    rules = _initial_rules(fixture)
    created = structure_maps.create_structure_map(
        fmr_client,
        AGENCY,
        map_id,
        "1.0",
        "MCP test structure map",
        None,
        {
            "type": "dataflow",
            "agency": AGENCY,
            "id": fixture["source_dataflow_id"],
            "version": "1.0",
        },
        f"Dataflow={AGENCY}:{fixture['target_dataflow_id']}(1.0)",
        rules,
    )
    assert created["success"], created["message"]

    fetched = structure_maps.get_structure_map(fmr_client, AGENCY, map_id, "1.0")
    maps_by_type = {rule["type"]: rule for rule in fetched["maps"]}
    assert set(maps_by_type) == {
        "component",
        "multi_component",
        "fixed_value",
        "implicit",
        "date_pattern",
    }
    assert maps_by_type["component"]["representation_map"].endswith(
        f"RepresentationMap={AGENCY}:{fixture['representation_map_id']}(1.0)"
    )
    assert maps_by_type["multi_component"]["source"] == ["COUNTRY", "CURRENCY"]
    assert maps_by_type["multi_component"]["target"] == ["CURRENCY"]
    assert maps_by_type["multi_component"]["representation_map"].endswith(
        f"RepresentationMap={AGENCY}:{fixture['multi_map_id']}(1.0)"
    )
    assert maps_by_type["fixed_value"]["value"] == "F"
    assert maps_by_type["implicit"]["source"] == "OBS_CONF"
    assert maps_by_type["date_pattern"]["frequency"] == "M"
    assert any(
        structure_map["id"] == map_id
        for structure_map in structure_maps.list_structure_maps(fmr_client, AGENCY)
    )

    with pytest.raises(ValueError, match="already exists"):
        structure_maps.create_structure_map(
            fmr_client,
            AGENCY,
            map_id,
            "1.0",
            "duplicate",
            None,
            f"Dataflow={AGENCY}:{fixture['source_dataflow_id']}(1.0)",
            f"Dataflow={AGENCY}:{fixture['target_dataflow_id']}(1.0)",
            rules,
        )

    with pytest.raises(ValueError, match="Unknown map rule type: 'zzz'"):
        structure_maps.create_structure_map(
            fmr_client,
            AGENCY,
            _new_id("SM_UNKNOWN_RULE"),
            "1.0",
            "unknown rule",
            None,
            f"Dataflow={AGENCY}:{fixture['source_dataflow_id']}(1.0)",
            f"Dataflow={AGENCY}:{fixture['target_dataflow_id']}(1.0)",
            [{"type": "zzz"}],
        )

    with pytest.raises(ValueError, match="unique targets"):
        structure_maps.create_structure_map(
            fmr_client,
            AGENCY,
            _new_id("SM_DUP_TARGET"),
            "1.0",
            "duplicate targets",
            None,
            f"Dataflow={AGENCY}:{fixture['source_dataflow_id']}(1.0)",
            f"Dataflow={AGENCY}:{fixture['target_dataflow_id']}(1.0)",
            [
                {"type": "implicit", "source": "A", "target": "DUP"},
                {"type": "implicit", "source": "B", "target": "DUP"},
            ],
        )

    updated = structure_maps.update_structure_map(
        fmr_client,
        AGENCY,
        map_id,
        "1.0",
        add_maps=[
            {
                "type": "multi_component",
                "source": ["COUNTRY", "CURRENCY"],
                "target": ["COUNTRY"],
                "representation_map": f"RepresentationMap={AGENCY}:"
                f"{fixture['multi_map_id']}(1.0)",
            }
        ],
        modify_maps=[
            {
                "type": "multi_component",
                "source": ["COUNTRY", "CURRENCY"],
                "target": ["CURRENCY"],
                "representation_map": f"RepresentationMap={AGENCY}:"
                f"{fixture['multi_map_id']}(1.0)",
            },
            {
                "type": "fixed_value",
                "target": "STATUS",
                "value": "N",
            },
        ],
        remove_map_targets=["CONF_STATUS"],
    )
    assert updated["success"], updated["message"]
    fetched = structure_maps.get_structure_map(fmr_client, AGENCY, map_id, "1.0")
    target_keys = {str(rule["target"]) for rule in fetched["maps"]}
    assert "['COUNTRY']" in target_keys
    assert "CONF_STATUS" not in target_keys
    assert (
        next(rule for rule in fetched["maps"] if rule["type"] == "fixed_value")["value"]
        == "N"
    )

    with pytest.raises(ValueError, match="already exist"):
        structure_maps.update_structure_map(
            fmr_client,
            AGENCY,
            map_id,
            "1.0",
            add_maps=[{"type": "fixed_value", "target": "STATUS", "value": "F"}],
        )
    with pytest.raises(ValueError, match="non-existent"):
        structure_maps.update_structure_map(
            fmr_client,
            AGENCY,
            map_id,
            "1.0",
            modify_maps=[{"type": "fixed_value", "target": "MISSING", "value": "F"}],
        )
    with pytest.raises(ValueError, match="non-existent"):
        structure_maps.update_structure_map(
            fmr_client,
            AGENCY,
            map_id,
            "1.0",
            remove_map_targets=["MISSING"],
        )

    dry_map_id = _new_id("SM_DRY")
    dry_create = structure_maps.create_structure_map(
        fmr_client,
        AGENCY,
        dry_map_id,
        "1.0",
        "Dry-run structure map",
        None,
        f"Dataflow={AGENCY}:{fixture['source_dataflow_id']}(1.0)",
        f"Dataflow={AGENCY}:{fixture['target_dataflow_id']}(1.0)",
        [{"type": "implicit", "source": "OBS_CONF", "target": "CONF_STATUS"}],
        dry_run=True,
    )
    assert dry_create["success"] and dry_create["dry_run"]
    with pytest.raises(ValueError, match="not found"):
        structure_maps.get_structure_map(fmr_client, AGENCY, dry_map_id, "1.0")

    structure_maps.create_structure_map(
        fmr_client,
        AGENCY,
        dry_map_id,
        "1.0",
        "Dry-run structure map",
        None,
        f"Dataflow={AGENCY}:{fixture['source_dataflow_id']}(1.0)",
        f"Dataflow={AGENCY}:{fixture['target_dataflow_id']}(1.0)",
        [{"type": "implicit", "source": "OBS_CONF", "target": "CONF_STATUS"}],
    )
    dry_update = structure_maps.update_structure_map(
        fmr_client,
        AGENCY,
        dry_map_id,
        "1.0",
        add_maps=[{"type": "fixed_value", "target": "DRY_ADDED", "value": "X"}],
        dry_run=True,
    )
    assert dry_update["success"] and dry_update["dry_run"]
    fetched_dry = structure_maps.get_structure_map(
        fmr_client, AGENCY, dry_map_id, "1.0"
    )
    assert [rule["type"] for rule in fetched_dry["maps"]] == ["implicit"]


def test_structure_map_rule_conversion():
    """Round-trip all supported rule shapes without requiring a registry."""
    fixture = {
        "representation_map": (
            f"urn:sdmx:org.sdmx.infomodel.structuremapping."
            f"RepresentationMap={AGENCY}:RM(1.0)"
        ),
        "multi_map": (
            f"urn:sdmx:org.sdmx.infomodel.structuremapping."
            f"RepresentationMap={AGENCY}:MRM(1.0)"
        ),
    }
    rules = [
        {
            "type": "component",
            "source": "A",
            "target": "B",
            "representation_map": fixture["representation_map"],
        },
        {
            "type": "multi_component",
            "source": ["A", "B"],
            "target": ["C"],
            "representation_map": fixture["multi_map"],
        },
        {"type": "fixed_value", "target": "D", "value": "X"},
        {"type": "implicit", "source": "E", "target": "F"},
        {
            "type": "date_pattern",
            "source": "G",
            "target": "H",
            "pattern": "MMM yy",
            "frequency": "M",
        },
    ]
    converted = [
        structure_maps._map_rule_to_dict(structure_maps._dict_to_map_rule(rule))
        for rule in rules
    ]
    assert [rule["type"] for rule in converted] == [
        "component",
        "multi_component",
        "fixed_value",
        "implicit",
        "date_pattern",
    ]
    assert converted[0]["representation_map"] == fixture["representation_map"]
    assert converted[1]["source"] == ["A", "B"]
    assert converted[1]["target"] == ["C"]
    assert converted[2]["located_in"] == "target"
    assert converted[4]["pattern_type"] == "fixed"
    assert structure_maps._target_key(["CURRENCY"]) == structure_maps._target_key(
        ("CURRENCY",)
    )
    with pytest.raises(ValueError, match="Unknown map rule type: 'zzz'"):
        structure_maps._map_target_key({"type": "zzz"})
    with pytest.raises(ValueError, match="Unknown map rule type"):
        structure_maps._map_target_key({"type": []})


@pytest.mark.parametrize("rule_type", ["component", "multi_component"])
@pytest.mark.parametrize("reference", [{}, {"representation_map": None}])
def test_missing_representation_map_identifies_rule(rule_type, reference):
    """Missing references identify the rule, not unrelated representation maps."""
    rule = {
        "type": rule_type,
        "source": "OBS_VALUE" if rule_type == "component" else ["METRIC"],
        "target": "OBS_VALUE" if rule_type == "component" else ["BS_ITEM"],
        **reference,
    }
    with pytest.raises(ValueError) as error:
        structure_maps._dict_to_map_rule(rule)

    message = str(error.value)
    assert rule_type in message
    assert repr(rule["source"]) in message
    assert repr(rule["target"]) in message
    assert "requires 'representation_map'" in message
    if rule_type == "component":
        assert "type='implicit'" in message


@pytest.mark.parametrize("reference", ["", 42, {"id": "RM"}])
def test_invalid_representation_map_identifies_rule(reference):
    with pytest.raises(ValueError, match="Invalid 'representation_map'.*OBS_VALUE"):
        structure_maps._dict_to_map_rule(
            {
                "type": "component",
                "source": "OBS_VALUE",
                "target": "OBS_VALUE",
                "representation_map": reference,
            }
        )


@pytest.mark.parametrize("reference_form", ["urn", "coordinates"])
def test_direct_measure_copy_with_multi_representation_maps(reference_form):
    """The reported mapping accepts both reference forms after fixing OBS_VALUE."""
    agency = "DEMO_BANK"
    prefix = "urn:sdmx:org.sdmx.infomodel.structuremapping.RepresentationMap="

    def reference(map_id):
        if reference_form == "urn":
            return f"{prefix}{agency}:{map_id}(1.0)"
        return {"agency": agency, "id": map_id, "version": "1.0"}

    rules = (
        [
            {"type": "implicit", "source": name, "target": name}
            for name in ("BANK", "TIME_PERIOD", "OBS_VALUE")
        ]
        + [
            {
                "type": "multi_component",
                "source": ["METRIC"],
                "target": ["BS_ITEM", "BS_SUFFIX", "DATA_TYPE", "CURRENCY_TRANS"],
                "representation_map": reference("RM_METRIC_TO_BSI_ATTRIBUTES"),
            },
            {
                "type": "multi_component",
                "source": ["BANK", "CUSTOMER_SEGMENT"],
                "target": ["BS_COUNT_SECTOR"],
                "representation_map": reference("RM_BANK_SEGMENT_TO_SECTOR"),
            },
        ]
        + [
            {"type": "fixed_value", "target": target, "value": value}
            for target, value in (
                ("FREQ", "M"),
                ("REF_AREA", "DE"),
                ("ADJUSTMENT", "N"),
                ("MATURITY_ORIG", "A"),
                ("COUNTERPART_AREA", "U6"),
                ("UNIT_MULT", "6"),
            )
        ]
    )
    client = Mock(spec=FmrClient)
    client.get_structure_map.side_effect = NotFound("Not found", "Missing map")
    client.submit.return_value = SubmissionResult(
        success=True, dry_run=True, status_code=200, message=""
    )
    args = (
        client,
        agency,
        "SM_BANK_REPORT_TO_BSI_COLLECTION",
        "1.0",
        "Bank report to BSI collection mapping",
        None,
        f"DataStructure={agency}:DSD_BANK_REPORT(1.0)",
        f"DataStructure={agency}:DSD_BSI_COLLECTION_DEMO(1.0)",
    )

    # The original component rule fails before either referenced map is submitted.
    original_rules = [dict(rule) for rule in rules]
    original_rules[2]["type"] = "component"
    with pytest.raises(ValueError, match="OBS_VALUE.*requires 'representation_map'"):
        structure_maps.create_structure_map(*args, original_rules, dry_run=True)
    client.submit.assert_not_called()

    result = structure_maps.create_structure_map(*args, rules, dry_run=True)
    assert result["success"]
    submitted = client.submit.call_args.args[0]
    assert len(submitted.maps) == 11
    assert isinstance(submitted.maps[2], ImplicitComponentMap)
    for rule, map_id in zip(
        submitted.maps[3:5],
        ("RM_METRIC_TO_BSI_ATTRIBUTES", "RM_BANK_SEGMENT_TO_SECTOR"),
    ):
        assert isinstance(rule, MultiComponentMap)
        assert rule.values == f"{prefix}{agency}:{map_id}(1.0)"
    client.submit.assert_called_once_with(submitted, dry_run=True)


def test_update_multi_component_rule_matches_tuple_target():
    """Match input list targets to tuple targets returned by pysdmx."""

    class FakeClient:
        def __init__(self):
            self.structure_map = StructureMap(
                id="SM",
                agency=AGENCY,
                version="1.0",
                name="Test",
                description=None,
                source="source",
                target="target",
                maps=[
                    MultiComponentMap(
                        source=("COUNTRY", "CURRENCY"),
                        target=("CURRENCY",),
                        values="RepresentationMap=BIS:MRM(1.0)",
                    )
                ],
            )
            self.submitted: StructureMap | None = None

        def get_structure_map(self, agency, structure_map_id, version):
            return self.structure_map

        def submit(self, structure_map, dry_run=False):
            self.submitted = structure_map
            return SubmissionResult(
                success=True, dry_run=dry_run, status_code=200, message=""
            )

    client = FakeClient()
    result = structure_maps.update_structure_map(
        cast(FmrClient, client),
        AGENCY,
        "SM",
        "1.0",
        modify_maps=[
            {
                "type": "multi_component",
                "source": ["COUNTRY", "CURRENCY"],
                "target": ["CURRENCY"],
                "representation_map": "RepresentationMap=BIS:MRM(1.0)",
            }
        ],
    )

    assert result["success"]
    assert client.submitted is not None
    assert len(client.submitted.maps) == 1
    assert client.submitted.maps[0].target == ["CURRENCY"]
