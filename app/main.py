
from contextlib import asynccontextmanager
from io import BytesIO

from fastapi import FastAPI, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlmodel import Session, select

from app.config import settings
from app.database import create_db_and_tables, get_session
from app.models import Product
from app.schemas import ProductIdea
from app.security import verify_admin_token
from app.services.product_factory import create_product_draft
from app.services.pdf_exporter import create_pdf


@asynccontextmanager
async def lifespan(app: FastAPI):
    create_db_and_tables()
    yield


app = FastAPI(
    title=settings.APP_NAME,
    description="Private AI Digital Business Platform",
    version="0.2.0",
    lifespan=lifespan
)


@app.get("/")
def home():
    return {
        "application": settings.APP_NAME,
        "status": "running",
        "message": "Welcome to AutoPilot AI"
    }


@app.get("/health")
def health():
    return {"status": "healthy"}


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
        raise HTTPException(status_code=404, detail="Product not found")

    return product


@app.get("/products/{product_id}/pdf")
def export_product_pdf(
    product_id: int,
    session: Session = Depends(get_session),
    authorized: bool = Depends(verify_admin_token)
):
    product = session.get(Product, product_id)

    if product is None:
        raise HTTPException(status_code=404, detail="Product not found")

    product_data = {
        "title": product.title or "Untitled Product",
        "description": product.description or "",
        "content_markdown": product.content_markdown or ""
    }

    try:
        pdf_bytes = create_pdf(product_data)
    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"PDF generation failed: {str(error)}"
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
        raise HTTPException(status_code=404, detail="Product not found")

    product.status = "approved"
    session.add(product)
    session.commit()
    session.refresh(product)

    return {
        "message": "Product approved",
        "product": product
    }
