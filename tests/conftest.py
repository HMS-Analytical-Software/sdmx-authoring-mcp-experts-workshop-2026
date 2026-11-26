"""Pytest fixtures for sdmx-authoring-mcp tests.

Tests drive the tool-implementation functions (agencies.py/codelists.py)
directly against a live FMR instance. Separate protocol regression tests
also cover FastMCP tool discovery and dispatch using an in-memory transport.

Tests are skipped if FMR is not reachable (e.g. the labspace stack is not
running), matching the pattern used by labspace/tests/integration.
"""

from __future__ import annotations

import os

import httpx
import pytest

from config import Settings
from fmr_client import FmrClient

BASE_HOST = os.getenv("BASE_HOST", "localhost")
FMR_PORT = int(os.getenv("FMR_PORT", "5000"))
FMR_TEST_USER = os.getenv("FMR_TEST_USER", "demo")
FMR_TEST_PASSWORD = os.getenv("FMR_TEST_PASSWORD", "password")
FMR_REQUIRED = os.getenv("FMR_REQUIRED", "").lower() in {"1", "true", "yes"}


def pytest_collection_modifyitems(items) -> None:
    """Mark tests using the live FMR fixture as integration tests."""
    marker = pytest.mark.fmr_integration
    for item in items:
        if "fmr_client" in item.fixturenames:
            item.add_marker(marker)


@pytest.fixture
def fmr_client() -> FmrClient:
    """An FmrClient pointed at the local dev FMR, optionally required by the harness."""
    settings = Settings(
        fmr_sdmx_url=f"http://{BASE_HOST}:{FMR_PORT}/sdmx/v2",
        fmr_submit_url=f"http://{BASE_HOST}:{FMR_PORT}/ws/secure/sdmxapi/rest/",
        fmr_root_user=FMR_TEST_USER,
        fmr_root_password=FMR_TEST_PASSWORD,
    )
    try:
        response = httpx.get(
            f"http://{BASE_HOST}:{FMR_PORT}/ws/fusion/info/product", timeout=5.0
        )
        response.raise_for_status()
    except (httpx.HTTPError, httpx.TransportError) as exc:
        message = f"FMR not reachable at {settings.fmr_sdmx_url}"
        if FMR_REQUIRED:
            pytest.fail(f"{message}: {exc}")
        pytest.skip(message)
    return FmrClient(settings)
