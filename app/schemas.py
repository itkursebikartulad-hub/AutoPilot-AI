
from typing import Literal
from pydantic import BaseModel, Field


class ProductIdea(BaseModel):
    topic: str = Field(
        min_length=3,
        max_length=200
    )

    audience: str = Field(
        min_length=3,
        max_length=200
    )

    format: Literal[
        "guide",
        "checklist",
        "planner",
        "worksheet",
        "template"
    ]

    language: Literal["en", "ka"] = "en"
