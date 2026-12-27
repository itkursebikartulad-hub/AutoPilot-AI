
from datetime import datetime, timezone
from typing import Optional

from sqlmodel import SQLModel, Field


class Product(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)

    title: str
    topic: str
    audience: str

    format: str
    language: str

    description: str
    content_markdown: str

    suggested_price_usd: float = 0.0

    status: str = "draft"

    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )
