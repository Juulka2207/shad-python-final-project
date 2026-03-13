from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import BaseModel


# ORM
class Book(BaseModel):
    __tablename__ = "books_table"

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(100), nullable=False)
    author: Mapped[str] = mapped_column(String(50), nullable=False)
    year: Mapped[int] = mapped_column(nullable=True)
    pages: Mapped[int]
    seller_id: Mapped[int | None] = mapped_column(ForeignKey("sellers_table.id"), nullable=True)

    seller: Mapped["Seller | None"] = relationship(  # noqa F821
        "Seller", back_populates="books"
    )
