
"""
AutoPilot AI — Autonomous Service Engine

Manages the system's own online services:
- Service catalog
- Service offer creation
- Pricing calculations
- Order creation
- Order status management
- Revenue tracking

This module does not process payments.
An order is not considered paid until payment is verified.
"""

from dataclasses import dataclass, asdict
from datetime import datetime, timezone
from enum import Enum
from typing import Optional
from uuid import uuid4


class ServiceStatus(str, Enum):
    DRAFT = "draft"
    ACTIVE = "active"
    PAUSED = "paused"


class OrderStatus(str, Enum):
    PENDING = "pending"
    PAID = "paid"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    CANCELLED = "cancelled"
    REFUNDED = "refunded"


@dataclass
class Service:
    service_id: str
    name: str
    description: str
    category: str
    price_usd: float
    estimated_hours: float
    status: str = ServiceStatus.DRAFT.value

    def to_dict(self):
        return asdict(self)


@dataclass
class ServiceOrder:
    order_id: str
    service_id: str
    customer_reference: str
    amount_usd: float
    status: str
    created_at: str
    updated_at: str
    requirements: str = ""
    result_reference: Optional[str] = None

    def to_dict(self):
        return asdict(self)


class ServiceEngine:

    def __init__(self):
        self.services = {}
        self.orders = {}

    @staticmethod
    def _validate_text(value, field, maximum=2000):
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"{field} cannot be empty.")

        if len(value.strip()) > maximum:
            raise ValueError(
                f"{field} exceeds {maximum} characters."
            )

        return value.strip()

    @staticmethod
    def _validate_price(price):
        if isinstance(price, bool) or not isinstance(
            price, (int, float)
        ):
            raise ValueError("Price must be a number.")

        if price <= 0:
            raise ValueError("Price must be greater than zero.")

        if price > 100000:
            raise ValueError("Price exceeds the allowed limit.")

        return round(float(price), 2)

    @staticmethod
    def _now():
        return datetime.now(timezone.utc).isoformat()

    def create_service(
        self,
        name,
        description,
        category,
        price_usd,
        estimated_hours,
    ):
        name = self._validate_text(name, "Service name", 150)
        description = self._validate_text(
            description, "Description", 5000
        )
        category = self._validate_text(
            category, "Category", 100
        )

        price_usd = self._validate_price(price_usd)

        if (
            isinstance(estimated_hours, bool)
            or not isinstance(estimated_hours, (int, float))
            or estimated_hours <= 0
            or estimated_hours > 10000
        ):
            raise ValueError("Invalid estimated work hours.")

        service = Service(
            service_id=str(uuid4()),
            name=name,
            description=description,
            category=category,
            price_usd=price_usd,
            estimated_hours=float(estimated_hours),
        )

        self.services[service.service_id] = service

        return service.to_dict()

    def activate_service(self, service_id):
        service = self._get_service(service_id)

        service.status = ServiceStatus.ACTIVE.value

        return service.to_dict()

    def pause_service(self, service_id):
        service = self._get_service(service_id)

        service.status = ServiceStatus.PAUSED.value

        return service.to_dict()

    def update_price(self, service_id, new_price_usd):
        service = self._get_service(service_id)

        service.price_usd = self._validate_price(
            new_price_usd
        )

        return service.to_dict()

    def _get_service(self, service_id):
        service = self.services.get(service_id)

        if service is None:
            raise ValueError("Service not found.")

        return service

    def list_services(self, active_only=False):
        results = []

        for service in self.services.values():
            if (
                active_only
                and service.status != ServiceStatus.ACTIVE.value
            ):
                continue

            results.append(service.to_dict())

        return results

    def create_order(
        self,
        service_id,
        customer_reference,
        requirements="",
    ):
        service = self._get_service(service_id)

        if service.status != ServiceStatus.ACTIVE.value:
            raise ValueError("This service is not available.")

        customer_reference = self._validate_text(
            customer_reference,
            "Customer reference",
            200,
        )

        if requirements:
            requirements = self._validate_text(
                requirements,
                "Requirements",
                5000,
            )

        now = self._now()

        order = ServiceOrder(
            order_id=str(uuid4()),
            service_id=service_id,
            customer_reference=customer_reference,
            amount_usd=service.price_usd,
            status=OrderStatus.PENDING.value,
            created_at=now,
            updated_at=now,
            requirements=requirements,
        )

        self.orders[order.order_id] = order

        return order.to_dict()

    def confirm_payment(self, order_id, verified=False):
        """
        Call only after actual payment has been independently
        verified through a trusted payment provider or bank.
        """

        order = self._get_order(order_id)

        if verified is not True:
            raise PermissionError(
                "Payment must be verified before confirmation."
            )

        if order.status != OrderStatus.PENDING.value:
            raise ValueError(
                "Only pending orders can be paid."
            )

        order.status = OrderStatus.PAID.value
        order.updated_at = self._now()

        return order.to_dict()

    def start_order(self, order_id):
        order = self._get_order(order_id)

        if order.status != OrderStatus.PAID.value:
            raise ValueError(
                "Order must be paid before work starts."
            )

        order.status = OrderStatus.IN_PROGRESS.value
        order.updated_at = self._now()

        return order.to_dict()

    def complete_order(
        self,
        order_id,
        result_reference,
    ):
        order = self._get_order(order_id)

        if order.status != OrderStatus.IN_PROGRESS.value:
            raise ValueError(
                "Only orders in progress can be completed."
            )

        order.result_reference = self._validate_text(
            result_reference,
            "Result reference",
            1000,
        )

        order.status = OrderStatus.COMPLETED.value
        order.updated_at = self._now()

        return order.to_dict()

    def cancel_order(self, order_id):
        order = self._get_order(order_id)

        if order.status not in (
            OrderStatus.PENDING.value,
            OrderStatus.PAID.value,
        ):
            raise ValueError(
                "This order cannot be cancelled."
            )

        order.status = OrderStatus.CANCELLED.value
        order.updated_at = self._now()

        return order.to_dict()

    def _get_order(self, order_id):
        order = self.orders.get(order_id)

        if order is None:
            raise ValueError("Order not found.")

        return order

    def get_order(self, order_id):
        return self._get_order(order_id).to_dict()

    def list_orders(self, status=None):
        results = []

        for order in self.orders.values():
            if status and order.status != status:
                continue

            results.append(order.to_dict())

        return results

    def get_financial_report(self):
        paid_statuses = {
            OrderStatus.PAID.value,
            OrderStatus.IN_PROGRESS.value,
            OrderStatus.COMPLETED.value,
        }

        paid_orders = [
            order
            for order in self.orders.values()
            if order.status in paid_statuses
        ]

        pending_orders = [
            order
            for order in self.orders.values()
            if order.status == OrderStatus.PENDING.value
        ]

        refunded_orders = [
            order
            for order in self.orders.values()
            if order.status == OrderStatus.REFUNDED.value
        ]

        gross_revenue = sum(
            order.amount_usd for order in paid_orders
        )

        refunds = sum(
            order.amount_usd for order in refunded_orders
        )

        return {
            "currency": "USD",
            "total_services": len(self.services),
            "active_services": sum(
                1 for service in self.services.values()
                if service.status == ServiceStatus.ACTIVE.value
            ),
            "total_orders": len(self.orders),
            "pending_orders": len(pending_orders),
            "paid_orders": len(paid_orders),
            "refunded_orders": len(refunded_orders),
            "gross_revenue_usd": round(gross_revenue, 2),
            "refunds_usd": round(refunds, 2),
            "net_revenue_before_costs_usd": round(
                gross_revenue - refunds, 2
            ),
            "note": (
                "Revenue is based on recorded payment "
                "confirmations. Operating costs and payment "
                "provider fees are not deducted here."
            ),
        }
