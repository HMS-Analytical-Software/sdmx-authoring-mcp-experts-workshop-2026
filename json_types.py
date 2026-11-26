"""Typed dictionaries for stable MCP JSON inputs and outputs."""

from __future__ import annotations

from datetime import datetime
from typing import Literal, NotRequired, TypeAlias, TypedDict


class ReferenceCoordinates(TypedDict):
    agency: str
    id: str
    version: str


ArtefactReference: TypeAlias = ReferenceCoordinates | str


class StructureReferenceCoordinates(ReferenceCoordinates):
    type: Literal["dataflow", "datastructure"]


StructureReference: TypeAlias = StructureReferenceCoordinates | str


class FacetValues(TypedDict, total=False):
    min_length: int
    max_length: int
    min_value: float
    max_value: float
    start_value: str
    end_value: str
    interval: str
    time_interval: str
    decimals: int
    pattern: str
    start_time: str
    end_time: str
    is_sequence: bool
    is_multilingual: bool


class ConceptValues(TypedDict):
    id: str
    name: str
    description: NotRequired[str | None]
    data_type: NotRequired[str | None]
    codelist: NotRequired[ArtefactReference | None]
    facets: NotRequired[FacetValues | None]


class ConceptUpdateValues(TypedDict):
    id: str
    name: NotRequired[str]
    description: NotRequired[str | None]
    data_type: NotRequired[str | None]
    codelist: NotRequired[ArtefactReference | None]
    facets: NotRequired[FacetValues | None]


class ComponentValues(TypedDict):
    id: str
    role: Literal["dimension", "attribute", "measure"]
    required: bool
    concept_id: str
    concept_scheme: ArtefactReference
    attachment_level: NotRequired[str | None]
    data_type: NotRequired[str | None]
    codelist: NotRequired[ArtefactReference | None]
    local_facets: NotRequired[FacetValues | None]
    name: NotRequired[str | None]
    description: NotRequired[str | None]


class ComponentUpdate(TypedDict):
    id: str
    role: NotRequired[Literal["dimension", "attribute", "measure"]]
    required: NotRequired[bool]
    concept_id: NotRequired[str]
    concept_scheme: NotRequired[ArtefactReference]
    attachment_level: NotRequired[str | None]
    data_type: NotRequired[str | None]
    codelist: NotRequired[ArtefactReference | None]
    local_facets: NotRequired[FacetValues | None]
    name: NotRequired[str | None]
    description: NotRequired[str | None]


class GroupValues(TypedDict):
    id: str
    dimensions: list[str]


class ValueMapValues(TypedDict):
    source: str
    target: str
    valid_from: NotRequired[str | None]
    valid_to: NotRequired[str | None]


class PythonValueMapValues(TypedDict):
    source: str
    target: str
    valid_from: NotRequired[str | datetime | None]
    valid_to: NotRequired[str | datetime | None]


ValueMapInput: TypeAlias = ValueMapValues | PythonValueMapValues


class MultiValueMapValues(TypedDict):
    source: list[str]
    target: list[str]
    valid_from: NotRequired[str | None]
    valid_to: NotRequired[str | None]


class PythonMultiValueMapValues(TypedDict):
    source: list[str]
    target: list[str]
    valid_from: NotRequired[str | datetime | None]
    valid_to: NotRequired[str | datetime | None]


MultiValueMapInput: TypeAlias = MultiValueMapValues | PythonMultiValueMapValues


class ComponentRuleValues(TypedDict):
    type: Literal["component"]
    source: str
    target: str
    representation_map: ArtefactReference


class MultiComponentRuleValues(TypedDict):
    type: Literal["multi_component"]
    source: list[str]
    target: list[str]
    representation_map: ArtefactReference


class FixedValueRuleValues(TypedDict):
    type: Literal["fixed_value"]
    target: str
    value: object
    located_in: NotRequired[Literal["source", "target"]]


class ImplicitRuleValues(TypedDict):
    type: Literal["implicit"]
    source: str
    target: str


class DatePatternRuleValues(TypedDict):
    type: Literal["date_pattern"]
    source: str
    target: str
    pattern: str
    frequency: str
    id: NotRequired[str | None]
    locale: NotRequired[str]
    pattern_type: NotRequired[Literal["fixed", "variable"]]
    resolve_period: NotRequired[
        Literal["startOfPeriod", "endOfPeriod", "midPeriod"] | None
    ]


StructureMapRuleValues: TypeAlias = (
    ComponentRuleValues
    | MultiComponentRuleValues
    | FixedValueRuleValues
    | ImplicitRuleValues
    | DatePatternRuleValues
)


class SubmissionResultValues(TypedDict):
    success: bool
    dry_run: bool
    status_code: int | None
    message: str
