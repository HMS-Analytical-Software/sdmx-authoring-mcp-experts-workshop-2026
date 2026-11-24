"""Latest-version defaults and MCP discovery/dispatch regressions."""

import asyncio
import inspect
from unittest.mock import Mock

import codelists
import concept_schemes
import data_structures
import dataflows
import pytest
import representation_maps
import server
import structure_maps
from fmr_client import FmrClient
from mcp.shared.memory import create_connected_server_and_client_session
from pysdmx.model import MultiRepresentationMap, RepresentationMap

GET_TOOLS = [
    ("get_codelist", codelists, "codelist_id", "get_codes"),
    ("get_concept_scheme", concept_schemes, "concept_scheme_id", "get_concepts"),
    ("get_data_structure", data_structures, "data_structure_id", "get_data_structures"),
    ("get_dataflow_structure", dataflows, "dataflow_id", "get_dataflow_details"),
    (
        "get_representation_map",
        representation_maps,
        "representation_map_id",
        "get_code_map",
    ),
    (
        "get_multi_representation_map",
        representation_maps,
        "representation_map_id",
        "get_code_map",
    ),
    ("get_structure_map", structure_maps, "structure_map_id", "get_mapping"),
]


@pytest.mark.parametrize("name,module,id_parameter,registry_method", GET_TOOLS)
def test_latest_version_default_in_every_layer(
    name, module, id_parameter, registry_method
):
    for function in (
        getattr(FmrClient, name),
        getattr(module, name),
        getattr(server, name),
    ):
        assert inspect.signature(function).parameters["version"].default == "~"


@pytest.mark.parametrize("name,module,id_parameter,registry_method", GET_TOOLS)
@pytest.mark.parametrize("version", [None, "2.0"])
def test_client_forwards_latest_or_explicit_version(
    name, module, id_parameter, registry_method, version
):
    client = FmrClient()
    registry = Mock()
    client._registry = registry
    result = Mock(
        spec=(
            MultiRepresentationMap
            if name == "get_multi_representation_map"
            else RepresentationMap
        )
    )
    getattr(registry, registry_method).return_value = (
        [result] if name == "get_data_structure" else result
    )

    arguments = () if version is None else (version,)
    assert getattr(client, name)("BIS", "EXAMPLE", *arguments) is result

    kwargs = {"detail": "schema"} if name == "get_dataflow_structure" else {}
    getattr(registry, registry_method).assert_called_once_with(
        "BIS", "EXAMPLE", version or "~", **kwargs
    )


@pytest.mark.parametrize("name,module,id_parameter,registry_method", GET_TOOLS)
def test_mcp_discovery_and_dispatch(
    name, module, id_parameter, registry_method, monkeypatch
):
    client = Mock()
    implementation = Mock(return_value={"id": "EXAMPLE", "version": "2.0"})
    monkeypatch.setattr(server, "_client", lambda: client)
    monkeypatch.setattr(module, name, implementation)

    async def check_protocol():
        async with create_connected_server_and_client_session(server.mcp) as session:
            tools = (await session.list_tools()).tools
            matches = [tool for tool in tools if tool.name == name]
            assert len(matches) == 1
            tool = matches[0]
            assert tool.inputSchema["properties"]["version"]["default"] == "~"
            assert set(tool.inputSchema["required"]) == {"agency", id_parameter}
            response = await session.call_tool(
                name, {"agency": "BIS", id_parameter: "EXAMPLE"}
            )
            assert not response.isError
            assert response.content

    asyncio.run(check_protocol())
    implementation.assert_called_once_with(client, "BIS", "EXAMPLE", "~")


def test_get_codelist_latest_against_fmr(fmr_client):
    """Read an existing codelist without creating or changing any artefacts."""
    available = fmr_client.list_codelists("BIS")
    if not available:
        pytest.skip("No BIS codelists available for read-only latest-version check")
    codelist_id = available[0].id
    latest = codelists.get_codelist(fmr_client, "BIS", codelist_id)
    assert latest == codelists.get_codelist(fmr_client, "BIS", codelist_id, "~")
    assert latest == codelists.get_codelist(
        fmr_client, "BIS", codelist_id, latest["version"]
    )
