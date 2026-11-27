"""Behavioral tests for codelist creation/update against a live FMR.

These exercise the full journey: create a codelist, reject a duplicate,
add and modify codes in place (same id+version), reject invalid add/modify
requests, list it back, and confirm dry_run previews without mutating FMR.
This also guards the "always resubmit the full merged artefact" design,
which was empirically verified to correctly union codes rather than
destructively replace them.
"""

import uuid
from types import SimpleNamespace

import pytest
from pysdmx.errors import Invalid
from pysdmx.io import write_sdmx
from pysdmx.io.format import Format
from pysdmx.model import Code, Codelist

import codelists
from fmr_client import FmrClient

AGENCY = "BIS"


def _new_codelist_id() -> str:
    return f"CL_MCP_TEST_{uuid.uuid4().hex[:8].upper()}"


def test_create_update_codelist_workflow(fmr_client):
    """Create, duplicate-reject, and in-place update a codelist against FMR."""
    codelist_id = _new_codelist_id()

    created = codelists.create_codelist(
        fmr_client,
        AGENCY,
        codelist_id,
        "1.0",
        "MCP test codelist",
        codes=[{"id": "A", "name": "Alpha"}],
    )
    assert created["success"], created["message"]

    fetched = codelists.get_codelist(fmr_client, AGENCY, codelist_id, "1.0")
    assert [c["id"] for c in fetched["codes"]] == ["A"]

    with pytest.raises(ValueError, match="already exists"):
        codelists.create_codelist(fmr_client, AGENCY, codelist_id, "1.0", "dup")

    updated = codelists.update_codelist(
        fmr_client,
        AGENCY,
        codelist_id,
        "1.0",
        add_codes=[{"id": "B", "name": "Beta"}],
        modify_codes=[{"id": "A", "name": "Alpha Updated"}],
    )
    assert updated["success"], updated["message"]

    fetched = codelists.get_codelist(fmr_client, AGENCY, codelist_id, "1.0")
    codes_by_id = {c["id"]: c["name"] for c in fetched["codes"]}
    assert codes_by_id == {"A": "Alpha Updated", "B": "Beta"}

    listed = codelists.list_codelists(fmr_client, AGENCY)
    assert any(cl["id"] == codelist_id for cl in listed)

    with pytest.raises(ValueError, match="already exists"):
        codelists.update_codelist(
            fmr_client, AGENCY, codelist_id, "1.0", add_codes=[{"id": "A", "name": "x"}]
        )

    with pytest.raises(ValueError, match="non-existent"):
        codelists.update_codelist(
            fmr_client,
            AGENCY,
            codelist_id,
            "1.0",
            modify_codes=[{"id": "ZZZ", "name": "x"}],
        )

    with pytest.raises(ValueError, match="does not exist"):
        codelists.update_codelist(
            fmr_client,
            AGENCY,
            "NO_SUCH_CODELIST",
            "1.0",
            add_codes=[{"id": "A", "name": "x"}],
        )


def test_update_codelist_dry_run_does_not_mutate_registry(fmr_client):
    """A dry_run update_codelist call must not change codes in FMR."""
    codelist_id = _new_codelist_id()
    codelists.create_codelist(
        fmr_client, AGENCY, codelist_id, "1.0", "dry run codelist", codes=[]
    )

    result = codelists.update_codelist(
        fmr_client,
        AGENCY,
        codelist_id,
        "1.0",
        add_codes=[{"id": "C", "name": "Gamma"}],
        dry_run=True,
    )
    assert result["success"]
    assert result["dry_run"]

    fetched = codelists.get_codelist(fmr_client, AGENCY, codelist_id, "1.0")
    assert fetched["codes"] == []


def test_list_codelists_tolerates_numeric_parent(monkeypatch):
    payload = write_sdmx(
        Codelist(
            id="CL_NUMERIC_PARENT",
            agency=AGENCY,
            version="1.0",
            name="Numeric parent",
            items=[Code(id="034", name="Child")],
        ),
        sdmx_format=Format.STRUCTURE_SDMX_ML_3_0,
        prettyprint=True,
    )
    assert payload is not None
    payload = payload.replace(
        '<com:Name xml:lang="en">Child</com:Name>',
        "<!-- legacy parent --><?legacy note?>"
        '<com:Name xml:lang="en">Child</com:Name><str:Parent>001</str:Parent>',
    )
    assert "<str:Parent>001</str:Parent>" in payload
    response = SimpleNamespace()
    response.status_code = 200
    response.text = payload
    response.raise_for_status = lambda: None
    monkeypatch.setattr("fmr_client.httpx.get", lambda *args, **kwargs: response)

    listed = FmrClient().list_codelists(AGENCY)

    assert len(listed) == 1
    assert [code.id for code in listed[0].codes] == ["034"]


def test_list_codelists_rejects_unrelated_schema_errors(monkeypatch):
    payload = write_sdmx(
        Codelist(
            id="CL_INVALID_PARENT_POSITION",
            agency=AGENCY,
            version="1.0",
            name="Invalid parent position",
            items=[Code(id="034", name="Child")],
        ),
        sdmx_format=Format.STRUCTURE_SDMX_ML_3_0,
        prettyprint=True,
    )
    assert payload is not None
    payload = payload.replace(
        '<str:Code id="034">',
        '<str:Code id="034"><str:Parent>001</str:Parent>',
    )
    response = SimpleNamespace(
        status_code=200, text=payload, raise_for_status=lambda: None
    )
    monkeypatch.setattr("fmr_client.httpx.get", lambda *args, **kwargs: response)

    with pytest.raises(Invalid):
        FmrClient().list_codelists(AGENCY)


def test_list_codelists_rejects_non_numeric_parent(monkeypatch):
    payload = write_sdmx(
        Codelist(
            id="CL_NON_NUMERIC_PARENT",
            agency=AGENCY,
            version="1.0",
            name="Non-numeric parent",
            items=[Code(id="034", name="Child")],
        ),
        sdmx_format=Format.STRUCTURE_SDMX_ML_3_0,
        prettyprint=True,
    )
    assert payload is not None
    payload = payload.replace(
        '<com:Name xml:lang="en">Child</com:Name>',
        '<com:Name xml:lang="en">Child</com:Name><str:Parent>?</str:Parent>',
    )
    response = SimpleNamespace(
        status_code=200, text=payload, raise_for_status=lambda: None
    )
    monkeypatch.setattr("fmr_client.httpx.get", lambda *args, **kwargs: response)

    with pytest.raises(Invalid):
        FmrClient().list_codelists(AGENCY)
