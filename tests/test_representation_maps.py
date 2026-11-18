"""Behavioral tests for representation map creation and updates against a live FMR."""

import uuid
from datetime import datetime

import codelists
import pytest
import representation_maps
from pysdmx.model import MultiRepresentationMap, MultiValueMap

AGENCY = "BIS"


def _new_id(prefix: str) -> str:
    return f"TEST_{prefix}_{uuid.uuid4().hex[:8].upper()}"


def _create_codelists(fmr_client) -> tuple[str, str, str]:
    source_id = _new_id("RM_SRC_CL")
    second_source_id = _new_id("RM_SRC2_CL")
    target_id = _new_id("RM_TGT_CL")
    codelists.create_codelist(
        fmr_client,
        AGENCY,
        source_id,
        "1.0",
        "Representation map source",
        codes=[
            {"id": "US", "name": "United States"},
            {"id": "DE", "name": "Germany"},
            {"id": "CA", "name": "Canada"},
        ],
    )
    codelists.create_codelist(
        fmr_client,
        AGENCY,
        second_source_id,
        "1.0",
        "Multi-map second source",
        codes=[
            {"id": "A", "name": "Alpha"},
            {"id": "B", "name": "Beta"},
            {"id": "C", "name": "Charlie"},
        ],
    )
    codelists.create_codelist(
        fmr_client,
        AGENCY,
        target_id,
        "1.0",
        "Representation map target",
        codes=[
            {"id": "USA", "name": "United States"},
            {"id": "DEU", "name": "Germany"},
            {"id": "CAN", "name": "Canada"},
            {"id": "USA_ALT", "name": "Alternative United States"},
        ],
    )
    return source_id, second_source_id, target_id


def _codelist_ref(codelist_id: str) -> dict:
    return {"agency": AGENCY, "id": codelist_id, "version": "1.0"}


def test_representation_map_helpers():
    """Resolve references and round-trip dates for both map types."""
    expected_ref = f"urn:sdmx:org.sdmx.infomodel.codelist.Codelist={AGENCY}:CL(1.0)"
    assert representation_maps._resolve_ref(_codelist_ref("CL")) == expected_ref
    assert representation_maps._resolve_ref("Codelist=BIS:CL(1.0)") == (
        "urn:sdmx:org.sdmx.infomodel.codelist.Codelist=BIS:CL(1.0)"
    )

    value_map = representation_maps._value_map_from_dict(
        {
            "source": "US",
            "target": "USA",
            "valid_from": "2020-01-01T00:00:00",
        }
    )
    assert value_map.valid_from == datetime(2020, 1, 1)
    assert representation_maps._value_map_to_dict(value_map)["valid_from"] == (
        "2020-01-01T00:00:00"
    )
    multi_map = representation_maps._multi_value_map_from_dict(
        {"source": ["DE", "B"], "target": ["DEU"]}
    )
    assert representation_maps._multi_value_map_to_dict(multi_map) == {
        "source": ["DE", "B"],
        "target": ["DEU"],
        "valid_from": None,
        "valid_to": None,
    }

    class ExistingMultiMap:
        def get_multi_representation_map(self, agency, map_id, version):
            return MultiRepresentationMap(
                id=map_id,
                agency=agency,
                version=version,
                source=["Codelist=BIS:SRC(1.0)"],
                target=["Codelist=BIS:TGT(1.0)"],
                maps=[MultiValueMap(source=["A"], target=["B"])],
            )

    with pytest.raises(ValueError, match="source must be a list"):
        representation_maps.update_multi_representation_map(
            ExistingMultiMap(),
            AGENCY,
            "MRM",
            "1.0",
            add_value_maps=[{"source": 3, "target": ["C"]}],
        )


def test_representation_map_workflow(fmr_client):
    """Create, validate, and update a single-source representation map."""
    source_id, _, target_id = _create_codelists(fmr_client)
    map_id = _new_id("RM")
    created = representation_maps.create_representation_map(
        fmr_client,
        AGENCY,
        map_id,
        "1.0",
        "Single-source map",
        None,
        _codelist_ref(source_id),
        _codelist_ref(target_id),
        [
            {
                "source": "US",
                "target": "USA",
                "valid_from": "2020-01-01T00:00:00",
            },
            {"source": "DE", "target": "DEU"},
        ],
    )
    assert created["success"], created["message"]

    fetched = representation_maps.get_representation_map(
        fmr_client, AGENCY, map_id, "1.0"
    )
    assert fetched["source"].endswith(f"Codelist={AGENCY}:{source_id}(1.0)")
    assert fetched["target"].endswith(f"Codelist={AGENCY}:{target_id}(1.0)")
    assert {value_map["source"] for value_map in fetched["value_maps"]} == {"US", "DE"}
    assert any(
        artefact["id"] == map_id
        for artefact in representation_maps.list_representation_maps(fmr_client, AGENCY)
    )
    # pysdmx's current SDMX-ML writer omits ValueMap validity attributes.
    assert fetched["value_maps"][0]["valid_from"] is None

    with pytest.raises(ValueError, match="already exists"):
        representation_maps.create_representation_map(
            fmr_client,
            AGENCY,
            map_id,
            "1.0",
            "duplicate",
            None,
            _codelist_ref(source_id),
            _codelist_ref(target_id),
            [],
        )

    updated = representation_maps.update_representation_map(
        fmr_client,
        AGENCY,
        map_id,
        "1.0",
        add_value_maps=[{"source": "CA", "target": "CAN"}],
        modify_value_maps=[{"source": "US", "target": "USA_ALT"}],
        remove_value_maps=["DE"],
    )
    assert updated["success"], updated["message"]
    fetched = representation_maps.get_representation_map(
        fmr_client, AGENCY, map_id, "1.0"
    )
    assert {value_map["source"] for value_map in fetched["value_maps"]} == {"US", "CA"}
    assert (
        next(
            value_map
            for value_map in fetched["value_maps"]
            if value_map["source"] == "US"
        )["target"]
        == "USA_ALT"
    )

    with pytest.raises(ValueError, match="already exist"):
        representation_maps.update_representation_map(
            fmr_client,
            AGENCY,
            map_id,
            "1.0",
            add_value_maps=[{"source": "US", "target": "USA"}],
        )
    with pytest.raises(ValueError, match="non-existent"):
        representation_maps.update_representation_map(
            fmr_client,
            AGENCY,
            map_id,
            "1.0",
            modify_value_maps=[{"source": "MISSING", "target": "USA"}],
        )
    with pytest.raises(ValueError, match="non-existent"):
        representation_maps.update_representation_map(
            fmr_client, AGENCY, map_id, "1.0", remove_value_maps=["MISSING"]
        )


def test_representation_map_dry_runs_do_not_mutate_registry(fmr_client):
    """Dry-run create and update previews must not change the registry."""
    source_id, _, target_id = _create_codelists(fmr_client)
    map_id = _new_id("RM_DRY")
    create_result = representation_maps.create_representation_map(
        fmr_client,
        AGENCY,
        map_id,
        "1.0",
        "Dry-run map",
        None,
        _codelist_ref(source_id),
        _codelist_ref(target_id),
        [{"source": "US", "target": "USA"}],
        dry_run=True,
    )
    assert create_result["success"]
    assert create_result["dry_run"]
    with pytest.raises(ValueError, match="not found"):
        representation_maps.get_representation_map(fmr_client, AGENCY, map_id, "1.0")

    representation_maps.create_representation_map(
        fmr_client,
        AGENCY,
        map_id,
        "1.0",
        "Dry-run map",
        None,
        _codelist_ref(source_id),
        _codelist_ref(target_id),
        [{"source": "US", "target": "USA"}],
    )
    update_result = representation_maps.update_representation_map(
        fmr_client,
        AGENCY,
        map_id,
        "1.0",
        add_value_maps=[{"source": "CA", "target": "CAN"}],
        dry_run=True,
    )
    assert update_result["success"]
    assert update_result["dry_run"]
    fetched = representation_maps.get_representation_map(
        fmr_client, AGENCY, map_id, "1.0"
    )
    assert [value_map["source"] for value_map in fetched["value_maps"]] == ["US"]


def test_multi_representation_map_workflow(fmr_client):
    """Create, validate, and update a multi-source representation map."""
    source_id, second_source_id, target_id = _create_codelists(fmr_client)
    map_id = _new_id("MRM")
    sources = [_codelist_ref(source_id), _codelist_ref(second_source_id)]
    targets = [_codelist_ref(target_id)]
    created = representation_maps.create_multi_representation_map(
        fmr_client,
        AGENCY,
        map_id,
        "1.0",
        "Multi-source map",
        None,
        sources,
        targets,
        [
            {"source": ["US", "A"], "target": ["USA"]},
            {"source": ["DE", "B"], "target": ["DEU"]},
        ],
    )
    assert created["success"], created["message"]

    fetched = representation_maps.get_multi_representation_map(
        fmr_client, AGENCY, map_id, "1.0"
    )
    assert len(fetched["sources"]) == 2
    assert len(fetched["targets"]) == 1
    assert {tuple(value_map["source"]) for value_map in fetched["value_maps"]} == {
        ("US", "A"),
        ("DE", "B"),
    }
    assert any(
        artefact["id"] == map_id
        for artefact in representation_maps.list_multi_representation_maps(
            fmr_client, AGENCY
        )
    )

    with pytest.raises(ValueError, match="already exists"):
        representation_maps.create_multi_representation_map(
            fmr_client,
            AGENCY,
            map_id,
            "1.0",
            "duplicate",
            None,
            sources,
            targets,
            [],
        )

    updated = representation_maps.update_multi_representation_map(
        fmr_client,
        AGENCY,
        map_id,
        "1.0",
        add_value_maps=[{"source": ["CA", "C"], "target": ["CAN"]}],
        modify_value_maps=[{"source": ["US", "A"], "target": ["USA_ALT"]}],
        remove_value_maps=[["DE", "B"]],
    )
    assert updated["success"], updated["message"]
    fetched = representation_maps.get_multi_representation_map(
        fmr_client, AGENCY, map_id, "1.0"
    )
    value_maps = {
        tuple(value_map["source"]): value_map for value_map in fetched["value_maps"]
    }
    assert set(value_maps) == {("US", "A"), ("CA", "C")}
    assert value_maps[("US", "A")]["target"] == ["USA_ALT"]

    with pytest.raises(ValueError, match="already exist"):
        representation_maps.update_multi_representation_map(
            fmr_client,
            AGENCY,
            map_id,
            "1.0",
            add_value_maps=[{"source": ["US", "A"], "target": ["USA"]}],
        )
    with pytest.raises(ValueError, match="non-existent"):
        representation_maps.update_multi_representation_map(
            fmr_client,
            AGENCY,
            map_id,
            "1.0",
            modify_value_maps=[{"source": ["X"], "target": ["USA"]}],
        )
    with pytest.raises(ValueError, match="non-existent"):
        representation_maps.update_multi_representation_map(
            fmr_client,
            AGENCY,
            map_id,
            "1.0",
            remove_value_maps=[["X"]],
        )


def test_multi_representation_map_dry_runs_do_not_mutate_registry(fmr_client):
    """Dry-run create and update previews must not change the registry."""
    source_id, second_source_id, target_id = _create_codelists(fmr_client)
    map_id = _new_id("MRM_DRY")
    sources = [_codelist_ref(source_id), _codelist_ref(second_source_id)]
    targets = [_codelist_ref(target_id)]
    create_result = representation_maps.create_multi_representation_map(
        fmr_client,
        AGENCY,
        map_id,
        "1.0",
        "Dry-run multi-map",
        None,
        sources,
        targets,
        [{"source": ["US", "A"], "target": ["USA"]}],
        dry_run=True,
    )
    assert create_result["success"]
    assert create_result["dry_run"]
    with pytest.raises(ValueError, match="not found"):
        representation_maps.get_multi_representation_map(
            fmr_client, AGENCY, map_id, "1.0"
        )

    representation_maps.create_multi_representation_map(
        fmr_client,
        AGENCY,
        map_id,
        "1.0",
        "Dry-run multi-map",
        None,
        sources,
        targets,
        [{"source": ["US", "A"], "target": ["USA"]}],
    )
    update_result = representation_maps.update_multi_representation_map(
        fmr_client,
        AGENCY,
        map_id,
        "1.0",
        add_value_maps=[{"source": ["CA", "C"], "target": ["CAN"]}],
        dry_run=True,
    )
    assert update_result["success"]
    assert update_result["dry_run"]
    fetched = representation_maps.get_multi_representation_map(
        fmr_client, AGENCY, map_id, "1.0"
    )
    assert [value_map["source"] for value_map in fetched["value_maps"]] == [["US", "A"]]
