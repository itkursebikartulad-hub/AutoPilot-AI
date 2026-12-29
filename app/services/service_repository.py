
"""
AutoPilot AI — Service Repository

Persistent SQLite storage for services and service orders.
Uses the existing SQLModel database and models.
"""

from datetime import datetime, timezone

from sqlmodel import Session, select

from app.database import engine, create_db_and_tables
from app.models import ServiceRecord, ServiceOrderRecord


def utc_now():
    return datetime.now(timezone.utc)


class ServiceRepository:

    def __init__(self):
        create_db_and_tables()

    # -------------------------
    # SERVICES
    # -------------------------

    def save_service(self, data: dict) -> dict:
        service_id = data.get("service_id")

        if not service_id:
            raise ValueError("service_id is required.")

        with Session(engine) as session:
            statement = select(ServiceRecord).where(
                ServiceRecord.service_id == service_id
            )

            service = session.exec(statement).first()

            if service is None:
                service = ServiceRecord(
                    service_id=service_id,
                    name=data["name"],
                    description=data["description"],
                    category=data["category"],
                    price_usd=float(data["price_usd"]),
                    estimated_hours=float(data["estimated_hours"]),
                    status=data.get("status", "draft"),
                )
                session.add(service)

            else:
                service.name = data["name"]
                service.description = data["description"]
                service.category = data["category"]
                service.price_usd = float(data["price_usd"])
                service.estimated_hours = float(
                    data["estimated_hours"]
                )
                service.status = data.get(
                    "status", service.status
                )
                service.updated_at = utc_now()

            session.commit()
            session.refresh(service)

            return service.model_dump()

    def get_service(self, service_id: str):
        with Session(engine) as session:
            statement = select(ServiceRecord).where(
                ServiceRecord.service_id == service_id
            )

            service = session.exec(statement).first()

            return service.model_dump() if service else None

    def list_services(self, active_only=False):
        with Session(engine) as session:
            statement = select(ServiceRecord)

            if active_only:
                statement = statement.where(
                    ServiceRecord.status == "active"
                )

            services = session.exec(statement).all()

            return [
                service.model_dump()
                for service in services
            ]

    def delete_service(self, service_id: str):
        with Session(engine) as session:
            statement = select(ServiceRecord).where(
                ServiceRecord.service_id == service_id
            )

            service = session.exec(statement).first()

            if service is None:
                return False

            # Do not delete services with existing orders.
            order_statement = select(ServiceOrderRecord).where(
                ServiceOrderRecord.service_id == service_id
            )

            existing_order = session.exec(
                order_statement
            ).first()

            if existing_order:
                raise ValueError(
                    "Cannot delete a service with existing orders."
                )

            session.delete(service)
            session.commit()

            return True

    # -------------------------
    # ORDERS
    # -------------------------

    def save_order(self, data: dict) -> dict:
        order_id = data.get("order_id")

        if not order_id:
            raise ValueError("order_id is required.")

        with Session(engine) as session:
            statement = select(ServiceOrderRecord).where(
                ServiceOrderRecord.order_id == order_id
            )

            order = session.exec(statement).first()

            if order is None:
                order = ServiceOrderRecord(
                    order_id=order_id,
                    service_id=data["service_id"],
                    customer_reference=data[
                        "customer_reference"
                    ],
                    amount_usd=float(data["amount_usd"]),
                    status=data.get("status", "pending"),
                    requirements=data.get("requirements", ""),
                    result_reference=data.get(
                        "result_reference"
                    ),
                    payment_reference=data.get(
                        "payment_reference"
                    ),
                )
                session.add(order)

            else:
                order.status = data.get(
                    "status", order.status
                )
                order.result_reference = data.get(
                    "result_reference",
                    order.result_reference,
                )
                order.payment_reference = data.get(
                    "payment_reference",
                    order.payment_reference,
                )
                order.updated_at = utc_now()

            session.commit()
            session.refresh(order)

            return order.model_dump()

    def get_order(self, order_id: str):
        with Session(engine) as session:
            statement = select(ServiceOrderRecord).where(
                ServiceOrderRecord.order_id == order_id
            )

            order = session.exec(statement).first()

            return order.model_dump() if order else None

    def list_orders(self, status=None):
        with Session(engine) as session:
            statement = select(ServiceOrderRecord)

            if status:
                statement = statement.where(
                    ServiceOrderRecord.status == status
                )

            orders = session.exec(statement).all()

            return [
                order.model_dump()
                for order in orders
            ]

    # -------------------------
    # FINANCIAL REPORT
    # -------------------------

    def get_financial_report(self):
        orders = self.list_orders()

        paid_statuses = {
            "paid",
            "in_progress",
            "completed",
        }

        paid_orders = [
            order for order in orders
            if order["status"] in paid_statuses
        ]

        pending_orders = [
            order for order in orders
            if order["status"] == "pending"
        ]

        refunded_orders = [
            order for order in orders
            if order["status"] == "refunded"
        ]

        gross_revenue = sum(
            order["amount_usd"]
            for order in paid_orders
        )

        refunds = sum(
            order["amount_usd"]
            for order in refunded_orders
        )

        return {
            "currency": "USD",
            "total_orders": len(orders),
            "paid_orders": len(paid_orders),
            "pending_orders": len(pending_orders),
            "refunded_orders": len(refunded_orders),
            "gross_revenue_usd": round(gross_revenue, 2),
            "refunds_usd": round(refunds, 2),
            "net_revenue_before_costs_usd": round(
                gross_revenue - refunds, 2
            ),
        }
