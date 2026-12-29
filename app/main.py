
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from io import BytesIO

from typing import Literal, Optional

from fastapi import (
    FastAPI,
    Depends,
    HTTPException,
    Request,
)
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from sqlmodel import Session, select

from app.config import settings
from app.database import create_db_and_tables, get_session
from app.models import Product, Payment
from app.schemas import ProductIdea, PaymentRequest
from app.security import verify_admin_token

from app.services.product_factory import create_product_draft
from app.services.pdf_exporter import create_pdf
from app.services.service_manager import PersistentServiceManager


# --------------------------------------------------
# REQUEST SCHEMAS
# --------------------------------------------------

class ServiceCreateRequest(BaseModel):
    name: str = Field(min_length=3, max_length=150)
    description: str = Field(min_length=3, max_length=5000)
    category: str = Field(min_length=2, max_length=100)
    price_usd: float = Field(gt=0, le=100000)
    estimated_hours: float = Field(gt=0, le=10000)


class ServicePriceRequest(BaseModel):
    price_usd: float = Field(gt=0, le=100000)


class OrderCreateRequest(BaseModel):
    service_id: str = Field(min_length=1, max_length=100)
    customer_reference: str = Field(min_length=1, max_length=200)
    requirements: str = Field(default="", max_length=5000)


class ManualPaymentVerification(BaseModel):
    verified: Literal[True]
    payment_reference: str = Field(min_length=3, max_length=200)


class OrderCompleteRequest(BaseModel):
    result_reference: str = Field(min_length=1, max_length=1000)


# --------------------------------------------------
# APPLICATION LIFESPAN
# --------------------------------------------------

@asynccontextmanager
async def lifespan(app: FastAPI):
    create_db_and_tables()

    app.state.service_manager = PersistentServiceManager()

    yield


app = FastAPI(
    title=settings.APP_NAME,
    description="Private Autonomous Income Agent",
    version="0.9.0",
    lifespan=lifespan
)


# --------------------------------------------------
# DEPENDENCIES
# --------------------------------------------------

def get_service_manager(request: Request):
    manager = getattr(
        request.app.state,
        "service_manager",
        None
    )

    if manager is None:
        raise HTTPException(
            status_code=503,
            detail="Service manager is not initialized."
        )

    return manager


def handle_service_error(error):
    message = str(error)

    if "not found" in message.lower():
        raise HTTPException(
            status_code=404,
            detail=message
        )

    raise HTTPException(
        status_code=400,
        detail=message
    )


# --------------------------------------------------
# HOME
# --------------------------------------------------

@app.get("/")
def home():
    return {
        "application": settings.APP_NAME,
        "status": "running",
        "version": "0.9.0",
        "message": "Welcome to AutoPilot AI"
    }


@app.get("/health")
def health():
    return {"status": "healthy"}


# --------------------------------------------------
# PRODUCTS
# --------------------------------------------------

@app.post("/products/ideas")
def create_product(
    idea: ProductIdea,
    session: Session = Depends(get_session),
    authorized: bool = Depends(verify_admin_token)
):
    product_data = create_product_draft(idea)

    product = Product(**product_data)

    session.add(product)
    session.commit()
    session.refresh(product)

    return product


@app.get("/products")
def list_products(
    session: Session = Depends(get_session),
    authorized: bool = Depends(verify_admin_token)
):
    statement = select(Product).order_by(Product.id.desc())
    return session.exec(statement).all()


@app.get("/products/{product_id}")
def get_product(
    product_id: int,
    session: Session = Depends(get_session),
    authorized: bool = Depends(verify_admin_token)
):
    product = session.get(Product, product_id)

    if product is None:
        raise HTTPException(
            status_code=404,
            detail="Product not found"
        )

    return product


@app.get("/products/{product_id}/pdf")
def export_product_pdf(
    product_id: int,
    session: Session = Depends(get_session),
    authorized: bool = Depends(verify_admin_token)
):
    product = session.get(Product, product_id)

    if product is None:
        raise HTTPException(
            status_code=404,
            detail="Product not found"
        )

    product_data = {
        "title": product.title or "Untitled Product",
        "description": product.description or "",
        "content_markdown": product.content_markdown or ""
    }

    try:
        pdf_bytes = create_pdf(product_data)

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="PDF generation failed"
        )

    filename = f"autopilot_product_{product.id}.pdf"

    return StreamingResponse(
        BytesIO(pdf_bytes),
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"'
        }
    )


@app.post("/products/{product_id}/approve")
def approve_product(
    product_id: int,
    session: Session = Depends(get_session),
    authorized: bool = Depends(verify_admin_token)
):
    product = session.get(Product, product_id)

    if product is None:
        raise HTTPException(
            status_code=404,
            detail="Product not found"
        )

    product.status = "approved"

    session.add(product)
    session.commit()
    session.refresh(product)

    return {
        "message": "Product approved",
        "product": product
    }


# --------------------------------------------------
# PRODUCT PAYMENTS
# --------------------------------------------------

@app.post("/payments/{product_id}")
def create_payment(
    product_id: int,
    request: PaymentRequest,
    session: Session = Depends(get_session),
    authorized: bool = Depends(verify_admin_token)
):
    product = session.get(Product, product_id)

    if product is None:
        raise HTTPException(
            status_code=404,
            detail="Product not found"
        )

    if request.currency == "GEL":
        amount = product.suggested_price_gel
    else:
        amount = product.suggested_price_usd

    if amount <= 0:
        raise HTTPException(
            status_code=400,
            detail="Product price is not configured"
        )

    payment = Payment(
        product_id=product.id,
        amount=round(amount, 2),
        currency=request.currency,
        payment_method=request.payment_method,
        status="pending"
    )

    session.add(payment)
    session.commit()
    session.refresh(payment)

    return {
        "message": "Payment created successfully",
        "payment": payment
    }


@app.get("/payments")
def list_payments(
    session: Session = Depends(get_session),
    authorized: bool = Depends(verify_admin_token)
):
    statement = select(Payment).order_by(Payment.id.desc())
    return session.exec(statement).all()


@app.get("/payments/{payment_id}")
def get_payment(
    payment_id: int,
    session: Session = Depends(get_session),
    authorized: bool = Depends(verify_admin_token)
):
    payment = session.get(Payment, payment_id)

    if payment is None:
        raise HTTPException(
            status_code=404,
            detail="Payment not found"
        )

    return payment


@app.post("/payments/{payment_id}/confirm")
def confirm_payment(
    payment_id: int,
    session: Session = Depends(get_session),
    authorized: bool = Depends(verify_admin_token)
):
    payment = session.get(Payment, payment_id)

    if payment is None:
        raise HTTPException(
            status_code=404,
            detail="Payment not found"
        )

    if payment.status == "confirmed":
        return {
            "message": "Payment already confirmed",
            "payment": payment
        }

    product = session.get(Product, payment.product_id)

    if product is None:
        raise HTTPException(
            status_code=404,
            detail="Product not found"
        )

    payment.status = "confirmed"
    payment.confirmed_at = datetime.now(timezone.utc)

    product.status = "approved"

    session.add(payment)
    session.add(product)
    session.commit()

    session.refresh(payment)
    session.refresh(product)

    return {
        "message": "Payment confirmed successfully",
        "payment": payment,
        "product": product
    }


# --------------------------------------------------
# OWN ONLINE SERVICES
# --------------------------------------------------

@app.post("/services")
def create_service(
    data: ServiceCreateRequest,
    manager=Depends(get_service_manager),
    authorized: bool = Depends(verify_admin_token)
):
    try:
        return manager.create_service(**data.model_dump())

    except ValueError as error:
        handle_service_error(error)


@app.get("/services")
def list_services(
    active_only: bool = False,
    manager=Depends(get_service_manager),
    authorized: bool = Depends(verify_admin_token)
):
    return manager.list_services(active_only=active_only)


@app.post("/services/{service_id}/activate")
def activate_service(
    service_id: str,
    manager=Depends(get_service_manager),
    authorized: bool = Depends(verify_admin_token)
):
    try:
        return manager.activate_service(service_id)

    except ValueError as error:
        handle_service_error(error)


@app.post("/services/{service_id}/pause")
def pause_service(
    service_id: str,
    manager=Depends(get_service_manager),
    authorized: bool = Depends(verify_admin_token)
):
    try:
        return manager.pause_service(service_id)

    except ValueError as error:
        handle_service_error(error)


@app.patch("/services/{service_id}/price")
def update_service_price(
    service_id: str,
    data: ServicePriceRequest,
    manager=Depends(get_service_manager),
    authorized: bool = Depends(verify_admin_token)
):
    try:
        return manager.update_price(
            service_id,
            data.price_usd
        )

    except ValueError as error:
        handle_service_error(error)


# --------------------------------------------------
# SERVICE ORDERS
# --------------------------------------------------

@app.post("/orders")
def create_order(
    data: OrderCreateRequest,
    manager=Depends(get_service_manager),
    authorized: bool = Depends(verify_admin_token)
):
    try:
        return manager.create_order(
            service_id=data.service_id,
            customer_reference=data.customer_reference,
            requirements=data.requirements
        )

    except ValueError as error:
        handle_service_error(error)


@app.get("/orders")
def list_orders(
    status: Optional[str] = None,
    manager=Depends(get_service_manager),
    authorized: bool = Depends(verify_admin_token)
):
    return manager.list_orders(status=status)


@app.get("/orders/{order_id}")
def get_order(
    order_id: str,
    manager=Depends(get_service_manager),
    authorized: bool = Depends(verify_admin_token)
):
    order = manager.get_order(order_id)

    if order is None:
        raise HTTPException(
            status_code=404,
            detail="Order not found"
        )

    return order


# --------------------------------------------------
# MANUAL SERVICE PAYMENT VERIFICATION
# --------------------------------------------------

@app.post("/orders/{order_id}/confirm-payment")
def confirm_service_payment(
    order_id: str,
    data: ManualPaymentVerification,
    manager=Depends(get_service_manager),
    authorized: bool = Depends(verify_admin_token)
):
    try:
        order = manager.engine.confirm_payment(
            order_id,
            verified=True
        )

        order["payment_reference"] = data.payment_reference

        return manager.repository.save_order(order)

    except ValueError as error:
        handle_service_error(error)

    except PermissionError as error:
        raise HTTPException(
            status_code=403,
            detail=str(error)
        )


# --------------------------------------------------
# START AND COMPLETE SERVICE ORDERS
# --------------------------------------------------

@app.post("/orders/{order_id}/start")
def start_order(
    order_id: str,
    manager=Depends(get_service_manager),
    authorized: bool = Depends(verify_admin_token)
):
    try:
        return manager.start_order(order_id)

    except ValueError as error:
        handle_service_error(error)


@app.post("/orders/{order_id}/complete")
def complete_order(
    order_id: str,
    data: OrderCompleteRequest,
    manager=Depends(get_service_manager),
    authorized: bool = Depends(verify_admin_token)
):
    try:
        return manager.complete_order(
            order_id,
            data.result_reference
        )

    except ValueError as error:
        handle_service_error(error)


@app.post("/orders/{order_id}/cancel")
def cancel_order(
    order_id: str,
    manager=Depends(get_service_manager),
    authorized: bool = Depends(verify_admin_token)
):
    try:
        return manager.cancel_order(order_id)

    except ValueError as error:
        handle_service_error(error)


# --------------------------------------------------
# FINANCIAL REPORT
# --------------------------------------------------

@app.get("/income/report")
def income_report(
    manager=Depends(get_service_manager),
    authorized: bool = Depends(verify_admin_token)
):
    return manager.get_financial_report()

