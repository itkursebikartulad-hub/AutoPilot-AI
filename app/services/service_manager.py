
"""
AutoPilot AI — Persistent Service Manager

Connects ServiceEngine with SQLite repository.
"""

from app.services.service_engine import ServiceEngine
from app.services.service_repository import ServiceRepository


class PersistentServiceManager:

    def __init__(self):
        self.engine = ServiceEngine()
        self.repository = ServiceRepository()

        self._restore_services()
        self._restore_orders()

    def _restore_services(self):
        for item in self.repository.list_services():
            self.engine.services[item["service_id"]] = (
                self._service_from_dict(item)
            )

    def _restore_orders(self):
        for item in self.repository.list_orders():
            self.engine.orders[item["order_id"]] = (
                self._order_from_dict(item)
            )

    @staticmethod
    def _service_from_dict(data):
        from app.services.service_engine import Service

        return Service(
            service_id=data["service_id"],
            name=data["name"],
            description=data["description"],
            category=data["category"],
            price_usd=data["price_usd"],
            estimated_hours=data["estimated_hours"],
            status=data["status"],
        )

    @staticmethod
    def _order_from_dict(data):
        from app.services.service_engine import ServiceOrder

        return ServiceOrder(
            order_id=data["order_id"],
            service_id=data["service_id"],
            customer_reference=data["customer_reference"],
            amount_usd=data["amount_usd"],
            status=data["status"],
            created_at=data["created_at"].isoformat()
            if hasattr(data["created_at"], "isoformat")
            else str(data["created_at"]),
            updated_at=data["updated_at"].isoformat()
            if hasattr(data["updated_at"], "isoformat")
            else str(data["updated_at"]),
            requirements=data.get("requirements", ""),
            result_reference=data.get("result_reference"),
        )

    def create_service(self, **kwargs):
        service = self.engine.create_service(**kwargs)

        return self.repository.save_service(service)

    def activate_service(self, service_id):
        service = self.engine.activate_service(service_id)

        return self.repository.save_service(service)

    def pause_service(self, service_id):
        service = self.engine.pause_service(service_id)

        return self.repository.save_service(service)

    def update_price(self, service_id, new_price_usd):
        service = self.engine.update_price(
            service_id,
            new_price_usd,
        )

        return self.repository.save_service(service)

    def list_services(self, active_only=False):
        return self.repository.list_services(active_only)

    def create_order(
        self,
        service_id,
        customer_reference,
        requirements="",
    ):
        order = self.engine.create_order(
            service_id=service_id,
            customer_reference=customer_reference,
            requirements=requirements,
        )

        return self.repository.save_order(order)

    def confirm_payment(self, order_id, verified=False):
        order = self.engine.confirm_payment(
            order_id,
            verified=verified,
        )

        return self.repository.save_order(order)

    def start_order(self, order_id):
        order = self.engine.start_order(order_id)

        return self.repository.save_order(order)

    def complete_order(self, order_id, result_reference):
        order = self.engine.complete_order(
            order_id,
            result_reference,
        )

        return self.repository.save_order(order)

    def cancel_order(self, order_id):
        order = self.engine.cancel_order(order_id)

        return self.repository.save_order(order)

    def get_order(self, order_id):
        return self.repository.get_order(order_id)

    def list_orders(self, status=None):
        return self.repository.list_orders(status)

    def get_financial_report(self):
        return self.repository.get_financial_report()
