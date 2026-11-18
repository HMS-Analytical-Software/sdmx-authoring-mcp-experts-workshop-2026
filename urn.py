"""Helpers for building and expanding SDMX URN references."""

_URN_PACKAGES = {
    "Codelist": "codelist",
    "ConceptScheme": "conceptscheme",
    "Dataflow": "datastructure",
    "DataStructure": "datastructure",
    "RepresentationMap": "structuremapping",
    "MultiRepresentationMap": "structuremapping",
    "StructureMap": "structuremapping",
}


def build_urn(sdmx_class: str, agency: str, id_: str, version: str) -> str:
    """Build a short-URN reference."""
    return f"{sdmx_class}={agency}:{id_}({version})"


def expand_urn(value: str, sdmx_class: str | None = None) -> str:
    """Expand a short reference; FMR's SDMX-ML writer requires full URNs."""
    if not isinstance(value, str):
        raise ValueError("An artefact reference must be a URN string.")
    inferred_class = sdmx_class or value.split("=", 1)[0]
    prefix = f"{inferred_class}="
    package = _URN_PACKAGES.get(inferred_class)
    if package is None or not value.startswith(prefix):
        return value
    return (
        f"urn:sdmx:org.sdmx.infomodel.{package}.{inferred_class}={value[len(prefix) :]}"
    )
