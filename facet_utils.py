"""Shared conversion helpers for SDMX facet values."""

from __future__ import annotations

from datetime import datetime

from pysdmx.model import Facets

FACET_FIELDS = (
    "min_length",
    "max_length",
    "min_value",
    "max_value",
    "start_value",
    "end_value",
    "interval",
    "time_interval",
    "decimals",
    "pattern",
    "start_time",
    "end_time",
    "is_sequence",
    "is_multilingual",
)
_FACET_FIELD_SET = frozenset(FACET_FIELDS)
_DATETIME_FIELDS = frozenset({"start_time", "end_time"})


def facets_from_dict(
    values: object,
    *,
    field_name: str,
    existing: Facets | None = None,
) -> Facets | None:
    """Build facets from a partial dictionary, preserving omitted existing fields."""
    if values is None:
        return None
    if not isinstance(values, dict):
        raise ValueError(f"'{field_name}' must be a dictionary.")
    unknown = set(values) - _FACET_FIELD_SET
    if unknown:
        raise ValueError(f"Unknown {field_name} facet(s): {sorted(unknown)}.")
    result = {
        field: getattr(existing, field)
        for field in FACET_FIELDS
        if existing is not None
    }
    result.update(values)
    for field in _DATETIME_FIELDS:
        value = result.get(field)
        if isinstance(value, str):
            try:
                result[field] = datetime.fromisoformat(value)
            except ValueError as exc:
                raise ValueError(
                    f"Facet '{field}' in '{field_name}' must be an ISO datetime."
                ) from exc
    return Facets(**result)


def facets_to_dict(facets: Facets | None) -> dict | None:
    """Serialize facets, using ISO strings for datetime bounds."""
    if facets is None:
        return None
    return {
        field: (value.isoformat() if isinstance(value, datetime) else value)
        for field in FACET_FIELDS
        if (value := getattr(facets, field)) is not None
    }
