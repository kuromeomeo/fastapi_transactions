from datetime import datetime
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from httpx import ASGITransport, AsyncClient

from app.api import transactions
from app.main import app


@pytest.mark.asyncio
async def test_recent_transaction_count_uses_stored_timestamp_format(monkeypatch):
    class FixedClock(datetime):
        @classmethod
        def utcnow(cls):
            return cls(2025, 4, 7, 8, 23, 10, 123456)

    collection = SimpleNamespace(
        count_documents=AsyncMock(return_value=101),
        insert_one=AsyncMock(),
    )
    db = SimpleNamespace(
        transactions=collection,
        fraudulent_transactions=SimpleNamespace(insert_one=AsyncMock()),
    )
    monkeypatch.setattr(transactions, "datetime", FixedClock)
    monkeypatch.setattr(transactions, "get_database", AsyncMock(return_value=db))

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.post("/transaction", json={"user_id": 42, "amount": 10})

    assert response.status_code == 200
    collection.count_documents.assert_awaited_once_with({
        "user_id": 42,
        "timestamp": {"$gt": "2025-04-07T08:23:00.123456"},
    })
    assert collection.insert_one.await_args.args[0]["status"] == "fraud_detected"
