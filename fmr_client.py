"""Thin wrapper around pysdmx for reading from and writing to the lab FMR.

Reads use ``pysdmx.api.fmr.RegistryClient`` (or a direct REST call for
collection-style listings the client does not expose). Writes serialise
``pysdmx.model`` objects with ``write_sdmx()`` and POST them to FMR's secure
structure submission endpoint using HTTP Basic auth.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any

import httpx
import lxml.etree as etree
from pysdmx.api.fmr import RegistryClient
from pysdmx.errors import Invalid, NotFound
from pysdmx.io import read_sdmx, write_sdmx
from pysdmx.io.format import Format
from pysdmx.model import (
    Codelist,
    ConceptScheme,
    Dataflow,
    DataflowInfo,
    DataStructureDefinition,
    MultiRepresentationMap,
    RepresentationMap,
    StructureMap,
)

from config import Settings, get_settings
from json_types import SubmissionResultValues


def _normalise_legacy_parents(payload: str) -> str | None:
    """Prefix legacy numeric or underscore-leading Parent values."""
    root = etree.fromstring(payload.encode())
    changed = False
    for element in root.iter():
        if (
            not isinstance(element.tag, str)
            or element.tag.rsplit("}", 1)[-1] != "Parent"
            or element.text is None
        ):
            continue
        if re.fullmatch(r"[0-9]+", element.text):
            element.text = f"P{element.text}"
        elif element.text.startswith("_"):
            element.text = f"P{element.text}"
        else:
            continue
        changed = True
    return (
        etree.tostring(root, encoding="UTF-8", xml_declaration=True).decode()
        if changed
        else None
    )


@dataclass
class SubmissionResult:
    """Outcome of submitting one or more maintainable artefacts to FMR.

    Attributes:
        success: Whether FMR reported every submitted artefact as successful.
        status_code: The HTTP status code of the submission request.
        message: The raw SDMX SubmitStructureResponse body (or serialised
            message, when ``dry_run`` was requested and nothing was posted).
        dry_run: Whether this result represents a preview (no POST was made).
    """

    success: bool
    status_code: int | None
    message: str
    dry_run: bool

    def to_dict(self) -> SubmissionResultValues:
        """Return the stable result shape exposed by mutation tools."""
        return {
            "success": self.success,
            "dry_run": self.dry_run,
            "status_code": self.status_code,
            "message": self.message,
        }


class FmrClient:
    """Read/write access to the lab FMR for a single request/tool call."""

    def __init__(self, settings: Settings | None = None) -> None:
        self._settings = settings or get_settings()
        self._registry = RegistryClient(self._settings.fmr_sdmx_url)

    # --- Reads -----------------------------------------------------------

    def get_agencies(self, parent_agency: str) -> list[Any]:
        """Return the sub-agencies maintained under ``parent_agency``.

        Returns an empty list if no agency scheme exists yet for
        ``parent_agency`` (rather than raising), since this is a common,
        expected state before the first agency is created under it.
        """
        try:
            return list(self._registry.get_agencies(parent_agency))
        except NotFound:
            return []

    def get_codelist(
        self, agency: str, codelist_id: str, version: str = "~"
    ) -> Codelist:
        """Return a single codelist. Raises ``pysdmx.errors.NotFound`` if absent."""
        return self._registry.get_codes(agency, codelist_id, version)

    def list_codelists(self, agency: str) -> list[Codelist]:
        """Return all codelists maintained by ``agency``.

        ``RegistryClient`` has no wildcard listing method for codelists, so
        this queries the structure REST API directly and parses the response.
        """
        return self._list_structures("codelist", agency, Codelist)

    def list_all_codelists(self) -> list[Codelist]:
        """Return every codelist version across all agencies."""
        return self._list_structures("codelist", "all", Codelist)

    def _list_structures(
        self, path: str, agency: str, artefact_type: type
    ) -> list[Any]:
        """Fetch every version of one artefact type through the FMR structure API."""
        url = f"{self._settings.fmr_sdmx_url}/structure/{path}/{agency}/all/all"
        response = httpx.get(
            url,
            headers={"Accept": "application/vnd.sdmx.structure+xml;version=3.0.0"},
            timeout=30.0,
        )
        if response.status_code == 404:
            return []
        response.raise_for_status()
        try:
            message = read_sdmx(response.text)
        except Invalid as exc:
            error = str(exc)
            if (
                path != "codelist"
                or "Element" not in error
                or "Parent" not in error
                or "[A-Za-z][A-Za-z0-9_" not in error
            ):
                raise
            normalised = _normalise_legacy_parents(response.text)
            if normalised is None:
                raise
            message = read_sdmx(normalised)
        return [s for s in (message.structures or []) if isinstance(s, artefact_type)]

    def get_concept_scheme(
        self, agency: str, id: str, version: str = "~"
    ) -> ConceptScheme:
        """Return a single concept scheme. Raises ``pysdmx.errors.NotFound`` if absent."""
        return self._registry.get_concepts(agency, id, version)

    def list_concept_schemes(self, agency: str) -> list[ConceptScheme]:
        """Return all concept schemes maintained by ``agency``."""
        return self._list_structures("conceptscheme", agency, ConceptScheme)

    def get_data_structure(
        self, agency: str, id: str, version: str = "~"
    ) -> DataStructureDefinition:
        """Return a single data structure. Raises ``NotFound`` if absent."""
        results = self._registry.get_data_structures(agency, id, version)
        if not results:
            raise NotFound(
                "Not found",
                f"DataStructureDefinition '{agency}:{id}({version})' not found.",
            )
        return results[0]

    def list_data_structures(self, agency: str) -> list[DataStructureDefinition]:
        """Return every version of data structures maintained by ``agency``."""
        return self._list_structures("datastructure", agency, DataStructureDefinition)

    def list_dataflows(self, agency: str) -> list[Dataflow]:
        """Return every version of dataflows maintained by ``agency``."""
        return self._list_structures("dataflow", agency, Dataflow)

    def get_dataflows(
        self, agency: str = "*", dataflow_id: str = "*", version: str = "~"
    ) -> list[Dataflow]:
        """Return the dataflow(s) matching the supplied parameters."""
        try:
            return list(self._registry.get_dataflows(agency, dataflow_id, version))
        except NotFound:
            return []

    def get_dataflow_structure(
        self, agency: str, dataflow_id: str, version: str = "~"
    ) -> DataflowInfo:
        """Return a dataflow's core info plus its resolved schema."""
        return self._registry.get_dataflow_details(
            agency, dataflow_id, version, detail="schema"
        )

    def get_structure_map(
        self, agency: str, id: str, version: str = "~"
    ) -> StructureMap:
        """Return a single structure map. Raises ``NotFound`` if absent."""
        return self._registry.get_mapping(agency, id, version)

    def list_structure_maps(self, agency: str) -> list[StructureMap]:
        """Return all structure maps maintained by ``agency``."""
        return self._list_structures("structuremap", agency, StructureMap)

    def get_representation_map(
        self, agency: str, id: str, version: str = "~"
    ) -> RepresentationMap:
        """Return a single-source/-target representation map."""
        result = self._registry.get_code_map(agency, id, version)
        if isinstance(result, MultiRepresentationMap):
            raise ValueError(
                f"'{agency}:{id}({version})' is a MultiRepresentationMap; "
                "use get_multi_representation_map instead."
            )
        return result

    def list_representation_maps(self, agency: str) -> list[RepresentationMap]:
        """Return all single-source/-target representation maps maintained by ``agency``."""
        return self._list_structures("representationmap", agency, RepresentationMap)

    def get_multi_representation_map(
        self, agency: str, id: str, version: str = "~"
    ) -> MultiRepresentationMap:
        """Return a multi-source/-target representation map."""
        result = self._registry.get_code_map(agency, id, version)
        if not isinstance(result, MultiRepresentationMap):
            raise ValueError(
                f"'{agency}:{id}({version})' is a RepresentationMap, not a "
                "MultiRepresentationMap; use get_representation_map instead."
            )
        return result

    def list_multi_representation_maps(
        self, agency: str
    ) -> list[MultiRepresentationMap]:
        """Return all multi-source/-target representation maps maintained by ``agency``."""
        return self._list_structures(
            "representationmap", agency, MultiRepresentationMap
        )

    # --- Writes ------------------------------------------------------------

    def submit(self, artefacts: Any, *, dry_run: bool) -> SubmissionResult:
        """Serialise ``artefacts`` and, unless ``dry_run``, submit them to FMR.

        Args:
            artefacts: A single maintainable pysdmx.model object, or a list of
                them (e.g. an ``AgencyScheme`` or ``Codelist``).
            dry_run: If True, only serialise and return the message; no HTTP
                request is made and FMR is not mutated.
        """
        sdmx_message = write_sdmx(
            artefacts,
            sdmx_format=Format.STRUCTURE_SDMX_ML_3_0,
            prettyprint=True,
        )

        if dry_run:
            return SubmissionResult(
                success=True,
                status_code=None,
                message=sdmx_message or "",
                dry_run=True,
            )

        response = httpx.post(
            self._settings.fmr_submit_url,
            content=sdmx_message,
            headers={"Content-Type": "application/xml"},
            auth=(self._settings.fmr_root_user, self._settings.fmr_root_password),
            timeout=30.0,
        )
        success = response.status_code == 200 and 'status="Success"' in response.text
        return SubmissionResult(
            success=success,
            status_code=response.status_code,
            message=response.text,
            dry_run=False,
        )
