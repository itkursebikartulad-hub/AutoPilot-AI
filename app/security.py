
import secrets

from fastapi import Header, HTTPException
from app.config import settings


def verify_admin_token(
    x_admin_token: str = Header(default="")
):
    if not secrets.compare_digest(
        x_admin_token,
        settings.ADMIN_TOKEN
    ):
        raise HTTPException(
            status_code=401,
            detail="Unauthorized access"
        )

    return True
