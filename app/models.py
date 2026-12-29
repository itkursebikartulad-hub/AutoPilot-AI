
from datetime import datetime, timezone
from typing import Optional

from sqlmodel import SQLModel, Field


def utc_now():
    return datetime.now(timezone.utc)


# --------------------------------------------------
# DIGITAL PRODUCTS — არსებული ფუნქციონალის შენარჩუნება
# --------------------------------------------------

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
    suggested_price_gel: float = 0.0

    status: str = "draft"

    created_at: datetime = Field(default_factory=utc_now)


# --------------------------------------------------
# PAYMENTS — არსებული გადახდების შენარჩუნება
# --------------------------------------------------

class Payment(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)

    product_id: int = Field(foreign_key="product.id")

    amount: float
    currency: str = "GEL"

    payment_method: str = "bank_transfer"
    status: str = "pending"

    reference: Optional[str] = None

    created_at: datetime = Field(default_factory=utc_now)
    confirmed_at: Optional[datetime] = None


# --------------------------------------------------
# SERVICES — საკუთარი ონლაინ სერვისები
# --------------------------------------------------

class ServiceRecord(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)

    service_id: str = Field(
        index=True,
        unique=True
    )

    name: str
    description: str
    category: str

    price_usd: float
    estimated_hours: float

    status: str = "draft"

    created_at: datetime = Field(default_factory=utc_now)
    updated_at: datetime = Field(default_factory=utc_now)


# --------------------------------------------------
# SERVICE ORDERS — შეკვეთები
# --------------------------------------------------

class ServiceOrderRecord(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)

    order_id: str = Field(
        index=True,
        unique=True
    )

    service_id: str = Field(
        foreign_key="servicerecord.service_id",
        index=True
    )

    customer_reference: str

    amount_usd: float
    status: str = "pending"

    requirements: str = ""

    result_reference: Optional[str] = None
    payment_reference: Optional[str] = None

    created_at: datetime = Field(default_factory=utc_now)
    updated_at: datetime = Field(default_factory=utc_now)


# --------------------------------------------------
# INCOME OPPORTUNITIES — შემოსავლის შესაძლებლობები
# --------------------------------------------------

class IncomeOpportunityRecord(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)

    external_id: Optional[str] = Field(
        default=None,
        index=True
    )

    title: str
    channel: str
    description: str = ""

    expected_revenue_usd: float = 0.0
    expected_cost_usd: float = 0.0
    expected_profit_usd: float = 0.0

    estimated_hours: float = 0.0
    hourly_profit_usd: float = 0.0

    confidence: float = 0.0
    risk: float = 0.0
    score: float = 0.0

    status: str = "review_required"
    verified: bool = False

    source: Optional[str] = None
    source_url: Optional[str] = None

    created_at: datetime = Field(default_factory=utc_now)
    updated_at: datetime = Field(default_factory=utc_now)
