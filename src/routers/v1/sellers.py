from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from src.configurations.auth import get_current_seller_id
from src.configurations.database import get_async_session
from src.schemas import (
    IncomingSeller,
    ReturnedAllSellers,
    ReturnedSeller,
    ReturnedSellerWithBooks,
    UpdateSeller,
)
from src.services import SellerService

sellers_router = APIRouter(prefix="/seller", tags=["sellers"])

DBSession = Annotated[AsyncSession, Depends(get_async_session)]


@sellers_router.post("/", response_model=ReturnedSeller, status_code=status.HTTP_201_CREATED)
async def create_seller(seller: IncomingSeller, session: DBSession):
    """POST api/v1/seller — регистрация продавца."""
    try:
        new_seller = await SellerService(session).create_seller(seller)
    except IntegrityError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Seller with email '{seller.e_mail}' already exists",
        )
    return new_seller


@sellers_router.get("/", response_model=ReturnedAllSellers)
async def get_all_sellers(session: DBSession):
    """GET api/v1/seller — список всех продавцов (без пароля)."""
    sellers = await SellerService(session).get_all_sellers()
    return {"sellers": sellers}


@sellers_router.get("/{seller_id}", response_model=ReturnedSellerWithBooks)
async def get_single_seller(
    seller_id: int,
    session: DBSession,
    current_seller_id: int = Depends(get_current_seller_id),
):
    """GET api/v1/seller/{seller_id} — данные продавца с его книгами (без пароля). Требует JWT."""
    seller = await SellerService(session).get_seller_by_id(seller_id)
    if seller is None:
        return Response(status_code=status.HTTP_404_NOT_FOUND)
    return seller


@sellers_router.put("/{seller_id}", response_model=ReturnedSeller)
async def update_seller(seller_id: int, update_data: UpdateSeller, session: DBSession):
    """PUT api/v1/seller/{seller_id} — обновление данных продавца (без книг и пароля)."""
    updated_seller = await SellerService(session).update_seller(seller_id, update_data)
    if updated_seller is None:
        return Response(status_code=status.HTTP_404_NOT_FOUND)
    return updated_seller


@sellers_router.delete("/{seller_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_seller(seller_id: int, session: DBSession):
    """DELETE api/v1/seller/{seller_id} — удаление продавца вместе с его книгами."""
    deleted = await SellerService(session).delete_seller(seller_id)
    if not deleted:
        return Response(status_code=status.HTTP_404_NOT_FOUND)
