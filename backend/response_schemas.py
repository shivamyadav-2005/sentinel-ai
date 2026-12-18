
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


ResponseActionStatus = Literal[
    "PENDING_APPROVAL",
    "APPROVED",
    "REJECTED",
    "SIMULATED",
]


class ResponsePlanCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    title: str = Field(
        min_length=3,
        max_length=150,
    )


class ResponseApproval(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    reviewer: str = Field(
        min_length=2,
        max_length=100,
    )

    note: str = Field(
        default="",
        max_length=2000,
    )


class ResponseRejection(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    reviewer: str = Field(
        min_length=2,
        max_length=100,
    )

    reason: str = Field(
        min_length=3,
        max_length=2000,
    )


class ResponseSimulationRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    confirmed: Literal[True]

    note: str = Field(
        default="",
        max_length=2000,
    )
