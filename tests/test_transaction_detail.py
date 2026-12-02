from types import SimpleNamespace
from unittest.mock import AsyncMock

from bson import ObjectId
from httpx import ASGITransport, AsyncClient
import pytest

from app.api import queries
from app.main import app


@pytest.mark.asyncio
async def test_transaction_detail_looks_up_public_id(monkeypatch):
    transaction_id = "507f1f77bcf86cd799439011"
    mongo_id = ObjectId("507f1f77bcf86cd799439012")
    transaction = {
        "_id": mongo_id,
        "transaction_id": transaction_id,
        "user_id": 42,
        "amount": 250,
        "status": "pending",
    }
    find_one = AsyncMock(return_value=transaction)
    db = SimpleNamespace(transactions=SimpleNamespace(find_one=find_one))
    monkeypatch.setattr(queries, "get_database", AsyncMock(return_value=db))

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get(f"/transactions/{transaction_id}")

    find_one.assert_awaited_once_with({"transaction_id": transaction_id})
    assert response.status_code == 200
    assert response.json() == {**transaction, "_id": str(mongo_id)}


@pytest.mark.asyncio
async def test_transaction_detail_returns_404_for_unknown_id(monkeypatch):
    find_one = AsyncMock(return_value=None)
    db = SimpleNamespace(transactions=SimpleNamespace(find_one=find_one))
    monkeypatch.setattr(queries, "get_database", AsyncMock(return_value=db))

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get("/transactions/507f1f77bcf86cd799439011")

    assert response.status_code == 404
    assert response.json() == {"detail": "Transaction not found"}
