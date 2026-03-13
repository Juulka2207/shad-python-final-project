import pytest
from fastapi import status
from sqlalchemy import select

from src.models.books import Book
from src.models.sellers import Seller

API_V1_URL_PREFIX = "/api/v1/seller"


@pytest.mark.asyncio()
async def test_create_seller(async_client):
    """POST /seller/ — регистрация нового продавца."""
    data = {
        "first_name": "Anna",
        "last_name": "Karenina",
        "e_mail": "anna@example.com",
        "password": "strongpass",
    }
    response = await async_client.post(f"{API_V1_URL_PREFIX}/", json=data)
    assert response.status_code == status.HTTP_201_CREATED

    result = response.json()
    assert result["first_name"] == "Anna"
    assert result["last_name"] == "Karenina"
    assert result["e_mail"] == "anna@example.com"
    assert "id" in result
    assert "password" not in result


@pytest.mark.asyncio()
async def test_create_seller_invalid_email(async_client):
    """POST /seller/ с неверным email — 422."""
    data = {
        "first_name": "Bad",
        "last_name": "Email",
        "e_mail": "not-an-email",
        "password": "pass",
    }
    response = await async_client.post(f"{API_V1_URL_PREFIX}/", json=data)
    assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT


@pytest.mark.asyncio()
async def test_create_seller_duplicate_email(db_session, async_client):
    """POST /seller/ с уже существующим email — 409."""
    seller = Seller(first_name="First", last_name="User", e_mail="dup@example.com", password="pass")
    db_session.add(seller)
    await db_session.flush()

    data = {
        "first_name": "Second",
        "last_name": "User",
        "e_mail": "dup@example.com",
        "password": "pass2",
    }
    response = await async_client.post(f"{API_V1_URL_PREFIX}/", json=data)
    assert response.status_code == status.HTTP_409_CONFLICT


@pytest.mark.asyncio()
async def test_get_all_sellers(db_session, async_client):
    """GET /seller/ — список продавцов без паролей."""
    seller1 = Seller(first_name="Fyodor", last_name="Dostoevsky", e_mail="fedor@example.com", password="pass1")
    seller2 = Seller(first_name="Leo", last_name="Tolstoy", e_mail="leo@example.com", password="pass2")
    db_session.add_all([seller1, seller2])
    await db_session.flush()

    response = await async_client.get(f"{API_V1_URL_PREFIX}/")
    assert response.status_code == status.HTTP_200_OK

    result = response.json()
    assert "sellers" in result
    assert len(result["sellers"]) == 2

    for seller in result["sellers"]:
        assert "password" not in seller
        assert "id" in seller
        assert "first_name" in seller
        assert "last_name" in seller
        assert "e_mail" in seller


@pytest.mark.asyncio()
async def test_get_single_seller(db_session, async_client):
    """GET /seller/{id} — данные продавца с книгами, без пароля. Требует JWT."""
    seller = Seller(first_name="Anton", last_name="Chekhov", e_mail="anton@example.com", password="pass")
    db_session.add(seller)
    await db_session.flush()

    book = Book(title="The Cherry Orchard", author="Chekhov", year=2022, pages=120, seller_id=seller.id)
    db_session.add(book)
    await db_session.flush()

    token_response = await async_client.post(
        "/api/v1/token/",
        json={"email": "anton@example.com", "password": "pass"},
    )
    token = token_response.json()["access_token"]

    response = await async_client.get(
        f"{API_V1_URL_PREFIX}/{seller.id}",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == status.HTTP_200_OK

    result = response.json()
    assert result["id"] == seller.id
    assert result["first_name"] == "Anton"
    assert result["last_name"] == "Chekhov"
    assert result["e_mail"] == "anton@example.com"
    assert "password" not in result
    assert "books" in result
    assert len(result["books"]) == 1
    assert result["books"][0]["title"] == "The Cherry Orchard"
    assert result["books"][0]["seller_id"] == seller.id


@pytest.mark.asyncio()
async def test_get_single_seller_unauthorized(async_client):
    """GET /seller/{id} без токена — 401."""
    response = await async_client.get(f"{API_V1_URL_PREFIX}/1")
    assert response.status_code == status.HTTP_401_UNAUTHORIZED


@pytest.mark.asyncio()
async def test_get_single_seller_not_found(async_client, auth_token):
    """GET /seller/{id} с несуществующим id — 404."""
    response = await async_client.get(
        f"{API_V1_URL_PREFIX}/999999",
        headers={"Authorization": f"Bearer {auth_token}"},
    )
    assert response.status_code == status.HTTP_404_NOT_FOUND


@pytest.mark.asyncio()
async def test_update_seller(db_session, async_client):
    """PUT /seller/{id} — обновление данных продавца."""
    seller = Seller(first_name="Old", last_name="Name", e_mail="old@example.com", password="pass")
    db_session.add(seller)
    await db_session.flush()

    update_data = {"first_name": "New", "last_name": "Surname", "e_mail": "new@example.com"}
    response = await async_client.put(f"{API_V1_URL_PREFIX}/{seller.id}", json=update_data)
    assert response.status_code == status.HTTP_200_OK

    result = response.json()
    assert result["first_name"] == "New"
    assert result["last_name"] == "Surname"
    assert result["e_mail"] == "new@example.com"
    assert "password" not in result

    await db_session.flush()
    updated = await db_session.get(Seller, seller.id)
    assert updated.first_name == "New"
    assert updated.last_name == "Surname"


@pytest.mark.asyncio()
async def test_update_seller_not_found(async_client):
    """PUT /seller/{id} с несуществующим id — 404."""
    update_data = {"first_name": "X", "last_name": "Y", "e_mail": "xy@example.com"}
    response = await async_client.put(f"{API_V1_URL_PREFIX}/999999", json=update_data)
    assert response.status_code == status.HTTP_404_NOT_FOUND


@pytest.mark.asyncio()
async def test_update_seller_invalid_body(async_client):
    """PUT /seller/{id} с неполным body — 422."""
    response = await async_client.put(f"{API_V1_URL_PREFIX}/1", json={"first_name": "Only"})
    assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT


@pytest.mark.asyncio()
async def test_delete_seller(db_session, async_client):
    """DELETE /seller/{id} — удаляет продавца вместе с его книгами."""
    seller = Seller(first_name="Del", last_name="Eter", e_mail="delete@example.com", password="pass")
    db_session.add(seller)
    await db_session.flush()

    book = Book(title="Book to delete", author="Author", year=2023, pages=50, seller_id=seller.id)
    db_session.add(book)
    await db_session.flush()

    seller_id = seller.id
    book_id = book.id

    response = await async_client.delete(f"{API_V1_URL_PREFIX}/{seller_id}")
    assert response.status_code == status.HTTP_204_NO_CONTENT

    await db_session.flush()

    deleted_seller = await db_session.get(Seller, seller_id)
    assert deleted_seller is None

    deleted_book = await db_session.get(Book, book_id)
    assert deleted_book is None


@pytest.mark.asyncio()
async def test_delete_seller_not_found(async_client):
    """DELETE /seller/{id} с несуществующим id — 404."""
    response = await async_client.delete(f"{API_V1_URL_PREFIX}/999999")
    assert response.status_code == status.HTTP_404_NOT_FOUND


@pytest.mark.asyncio()
async def test_get_token(db_session, async_client):
    """POST /token/ — получение JWT токена по email + password."""
    seller = Seller(first_name="Token", last_name="User", e_mail="token@example.com", password="mypassword")
    db_session.add(seller)
    await db_session.flush()

    response = await async_client.post(
        "/api/v1/token/",
        json={"email": "token@example.com", "password": "mypassword"},
    )
    assert response.status_code == status.HTTP_200_OK
    result = response.json()
    assert "access_token" in result
    assert result["token_type"] == "bearer"
    assert len(result["access_token"]) > 10


@pytest.mark.asyncio()
async def test_get_token_wrong_password(db_session, async_client):
    """POST /token/ с неверным паролем — 401."""
    seller = Seller(first_name="Token", last_name="User", e_mail="token2@example.com", password="correct")
    db_session.add(seller)
    await db_session.flush()

    response = await async_client.post(
        "/api/v1/token/",
        json={"email": "token2@example.com", "password": "wrong"},
    )
    assert response.status_code == status.HTTP_401_UNAUTHORIZED


@pytest.mark.asyncio()
async def test_get_token_nonexistent_email(async_client):
    """POST /token/ с несуществующим email — 401."""
    response = await async_client.post(
        "/api/v1/token/",
        json={"email": "nobody@example.com", "password": "pass"},
    )
    assert response.status_code == status.HTTP_401_UNAUTHORIZED
