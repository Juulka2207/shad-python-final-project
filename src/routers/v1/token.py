from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from src.configurations.auth import create_access_token
from src.configurations.database import get_async_session
from src.services import SellerService

token_router = APIRouter(prefix="/token", tags=["auth"])

DBSession = Annotated[AsyncSession, Depends(get_async_session)]


class TokenRequest(BaseModel):
    email: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


@token_router.post("/", response_model=TokenResponse)
async def get_token(credentials: TokenRequest, session: DBSession):
    """POST api/v1/token — получение JWT токена по email + password."""
    seller = await SellerService(session).get_seller_by_email(credentials.email)

    if seller is None or seller.password != credentials.password:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    token = create_access_token({"seller_id": seller.id, "email": seller.e_mail})
    return {"access_token": token, "token_type": "bearer"}
