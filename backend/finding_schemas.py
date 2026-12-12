from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class FindingStatusUpdate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    status: Literal[
        "OPEN",
        "ACKNOWLEDGED",
        "IN_PROGRESS",
        "RESOLVED",
    ]

    note: str = Field(
        default="",
        max_length=2000,
    )