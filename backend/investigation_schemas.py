
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


InvestigationStatus = Literal[
    "OPEN",
    "IN_PROGRESS",
    "COMPLETED",
]

RecordClassification = Literal[
    "CONFIRMED_FACT",
    "HYPOTHESIS",
    "RECOMMENDATION",
]

EvidenceSourceType = Literal[
    "MOCK",
    "LOG",
    "CONFIGURATION",
    "OBSERVATION",
]


class InvestigationCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    title: str = Field(
        min_length=3,
        max_length=150,
    )

    objective: str = Field(
        default="",
        max_length=2000,
    )


class InvestigationStatusUpdate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    status: InvestigationStatus

    note: str = Field(
        default="",
        max_length=2000,
    )


class InvestigationNoteCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    content: str = Field(
        min_length=1,
        max_length=5000,
    )

    classification: RecordClassification


class InvestigationEvidenceCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    title: str = Field(
        min_length=3,
        max_length=150,
    )

    description: str = Field(
        min_length=1,
        max_length=5000,
    )

    classification: RecordClassification

    source_type: EvidenceSourceType

    source_reference: str = Field(
        default="",
        max_length=500,
    )
