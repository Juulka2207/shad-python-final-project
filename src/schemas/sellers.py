from pydantic import BaseModel, EmailStr, field_validator
from pydantic_core import PydanticCustomError

from src.schemas.books import ReturnedBook

__all__ = [
    "IncomingSeller",
    "ReturnedSeller",
    "ReturnedSellerWithBooks",
    "ReturnedAllSellers",
    "UpdateSeller",
]


class BaseSeller(BaseModel):
    first_name: str
    last_name: str
    e_mail: str


class IncomingSeller(BaseSeller):
    password: str

    @field_validator("e_mail")
    @staticmethod
    def validate_email(val: str) -> str:
        if "@" not in val:
            raise PydanticCustomError("Validation error", "Invalid email address!")
        return val


class ReturnedSeller(BaseSeller):
    id: int


class ReturnedSellerWithBooks(ReturnedSeller):
    books: list[ReturnedBook] = []


class ReturnedAllSellers(BaseModel):
    sellers: list[ReturnedSeller]


class UpdateSeller(BaseSeller):
    pass
