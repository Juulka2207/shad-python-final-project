import pytest
from fastapi import status
from icecream import ic
from sqlalchemy import select

from src.models.books import Book
from src.models.sellers import Seller

API_V1_URL_PREFIX = "/api/v1/books"


@pytest.mark.asyncio()
async def test_create_book(async_client, auth_token):
    """POST /books/ — создание книги с токеном."""
    data = {
        "title": "Clean Architecture",
        "author": "Robert Martin",
        "count_pages": 300,
        "year": 2025,
    }
    response = await async_client.post(
        f"{API_V1_URL_PREFIX}/",
        json=data,
        headers={"Authorization": f"Bearer {auth_token}"},
    )
    assert response.status_code == status.HTTP_201_CREATED

    result_data = response.json()
    resp_book_id = result_data.pop("id", None)
    assert resp_book_id is not None
    result_data.pop("seller_id", None)

    assert result_data == {
        "title": "Clean Architecture",
        "author": "Robert Martin",
        "pages": 300,
        "year": 2025,
    }


@pytest.mark.asyncio()
async def test_create_book_unauthorized(async_client):
    """POST /books/ без токена — должен вернуть 401."""
    data = {
        "title": "Clean Architecture",
        "author": "Robert Martin",
        "count_pages": 300,
        "year": 2025,
    }
    response = await async_client.post(f"{API_V1_URL_PREFIX}/", json=data)
    assert response.status_code == status.HTTP_401_UNAUTHORIZED


@pytest.mark.asyncio()
async def test_create_book_with_old_year(async_client, auth_token):
    data = {
        "title": "Clean Architecture",
        "author": "Robert Martin",
        "count_pages": 300,
        "year": 1986,
    }
    response = await async_client.post(
        f"{API_V1_URL_PREFIX}/",
        json=data,
        headers={"Authorization": f"Bearer {auth_token}"},
    )
    assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT


@pytest.mark.asyncio()
async def test_get_books(db_session, async_client):
    book = Book(author="Pushkin", title="Eugeny Onegin", year=2021, pages=104)
    book_2 = Book(author="Lermontov", title="Mziri", year=2021, pages=108)
    db_session.add_all([book, book_2])
    await db_session.flush()

    response = await async_client.get(f"{API_V1_URL_PREFIX}/")
    assert response.status_code == status.HTTP_200_OK

    books_json = response.json()["books"]
    assert len(books_json) == 2

    titles = [b["title"] for b in books_json]
    assert "Eugeny Onegin" in titles
    assert "Mziri" in titles


@pytest.mark.asyncio()
async def test_get_single_book(db_session, async_client):
    book = Book(author="Pushkin", title="Eugeny Onegin", year=2021, pages=104)
    db_session.add(book)
    await db_session.flush()

    response = await async_client.get(f"{API_V1_URL_PREFIX}/{book.id}")
    assert response.status_code == status.HTTP_200_OK

    result = response.json()
    assert result["title"] == "Eugeny Onegin"
    assert result["author"] == "Pushkin"
    assert result["year"] == 2021
    assert result["pages"] == 104
    assert result["id"] == book.id


@pytest.mark.asyncio()
async def test_get_single_book_with_wrong_id(db_session, async_client):
    response = await async_client.get(f"{API_V1_URL_PREFIX}/999999")
    assert response.status_code == status.HTTP_404_NOT_FOUND


@pytest.mark.asyncio()
async def test_update_book(db_session, async_client, auth_token):
    book = Book(author="Pushkin", title="Eugeny Onegin", year=2021, pages=104)
    db_session.add(book)
    await db_session.flush()

    data = {
        "title": "Mziri",
        "author": "Lermontov",
        "pages": 250,
        "year": 2024,
        "id": book.id,
    }
    response = await async_client.put(
        f"{API_V1_URL_PREFIX}/{book.id}",
        json=data,
        headers={"Authorization": f"Bearer {auth_token}"},
    )
    assert response.status_code == status.HTTP_200_OK
    await db_session.flush()

    res = await db_session.get(Book, book.id)
    assert res.title == "Mziri"
    assert res.author == "Lermontov"
    assert res.pages == 250
    assert res.year == 2024


@pytest.mark.asyncio()
async def test_update_book_unauthorized(db_session, async_client):
    """PUT /books/{id} без токена — должен вернуть 401."""
    book = Book(author="Pushkin", title="Eugeny Onegin", year=2021, pages=104)
    db_session.add(book)
    await db_session.flush()

    data = {"title": "Mziri", "author": "Lermontov", "pages": 250, "year": 2024, "id": book.id}
    response = await async_client.put(f"{API_V1_URL_PREFIX}/{book.id}", json=data)
    assert response.status_code == status.HTTP_401_UNAUTHORIZED


@pytest.mark.asyncio()
async def test_update_book_not_found(async_client, auth_token):
    """PUT /books/{id} с несуществующим id — 404."""
    data = {"title": "Ghost", "author": "Nobody", "pages": 100, "year": 2024, "id": 999999}
    response = await async_client.put(
        f"{API_V1_URL_PREFIX}/999999",
        json=data,
        headers={"Authorization": f"Bearer {auth_token}"},
    )
    assert response.status_code == status.HTTP_404_NOT_FOUND


@pytest.mark.asyncio()
async def test_patch_book(db_session, async_client):
    """PATCH /books/{id} — частичное обновление книги."""
    book = Book(author="Pushkin", title="Eugeny Onegin", year=2021, pages=104)
    db_session.add(book)
    await db_session.flush()

    response = await async_client.patch(
        f"{API_V1_URL_PREFIX}/{book.id}",
        json={"pages": 999},
    )
    assert response.status_code == status.HTTP_200_OK

    result = response.json()
    assert result["pages"] == 999
    assert result["title"] == "Eugeny Onegin"
    assert result["author"] == "Pushkin"
    assert result["year"] == 2021


@pytest.mark.asyncio()
async def test_patch_book_not_found(async_client):
    """PATCH /books/{id} с несуществующим id — 404."""
    response = await async_client.patch(
        f"{API_V1_URL_PREFIX}/999999",
        json={"pages": 100},
    )
    assert response.status_code == status.HTTP_404_NOT_FOUND


@pytest.mark.asyncio()
async def test_delete_book(db_session, async_client):
    book = Book(author="Lermontov", title="Mtziri", pages=510, year=2024)
    db_session.add(book)
    await db_session.flush()
    ic(book.id)

    response = await async_client.delete(f"{API_V1_URL_PREFIX}/{book.id}")
    assert response.status_code == status.HTTP_204_NO_CONTENT

    await db_session.flush()
    all_books = await db_session.execute(select(Book))
    res = all_books.scalars().all()
    assert len(res) == 0


@pytest.mark.asyncio()
async def test_delete_book_with_invalid_book_id(db_session, async_client):
    book = Book(author="Lermontov", title="Mtziri", pages=510, year=2024)
    db_session.add(book)
    await db_session.flush()

    response = await async_client.delete(f"{API_V1_URL_PREFIX}/{book.id + 1}")
    assert response.status_code == status.HTTP_404_NOT_FOUND
