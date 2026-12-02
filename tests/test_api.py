import httpx
import asyncio
import pytest_asyncio
import pytest
import time

BASE_URL = "http://localhost:8000"

# Define event_loop for session scope if needed
@pytest_asyncio.fixture(scope="session")
def event_loop():
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()

# Use pytest_asyncio.fixture to ensure async_client returns an AsyncClient object
@pytest_asyncio.fixture(scope="function")
async def async_client():
    client = httpx.AsyncClient(base_url=BASE_URL)
    try:
        yield client
    finally:
        # Ensure proper cleanup of async client, only close if loop is still open
        loop = asyncio.get_event_loop()
        if not loop.is_closed():
            await client.aclose()

# Helper: Wait for enrichment completion
async def wait_for_enrichment(delay: float = 1.0):
    await asyncio.sleep(delay)

###############################################################################
# 1. Test API Total Transaction Amount (GET /totals)
###############################################################################
@pytest.mark.asyncio
async def test_totals(async_client: httpx.AsyncClient):
    user_id = 1101
    await async_client.post("/transaction", json={"user_id": user_id, "amount": 1000})
    await async_client.post("/transaction", json={"user_id": user_id, "amount": 500})
    await async_client.post("/transaction", json={"user_id": user_id, "amount": -300})

    await wait_for_enrichment(1.5)

    res = await async_client.get("/totals")
    assert res.status_code == 200, res.text
    totals = res.json()
    user_total = next((item for item in totals if item["user_id"] == user_id), None)
    assert user_total is not None, f"Không tìm thấy totals cho user {user_id}"
    assert user_total["total_amount"] == 1500

###############################################################################
# 2. Test Transaction History (GET /transactions/history)
###############################################################################
@pytest.mark.asyncio
async def test_transactions_history(async_client: httpx.AsyncClient):
    user_id = 1102
    await async_client.post("/transaction", json={"user_id": user_id, "amount": 250})
    await wait_for_enrichment(1.0)
    res = await async_client.get("/transactions/history")
    assert res.status_code == 200
    history = res.json()
    assert any(tx["user_id"] == user_id for tx in history)

###############################################################################
# 3. Test User's Transaction History (GET /transactions/history/{user_id})
###############################################################################
@pytest.mark.asyncio
async def test_user_transactions(async_client: httpx.AsyncClient):
    user_id = 1103
    await async_client.post("/transaction", json={"user_id": user_id, "amount": 777})
    await wait_for_enrichment(1.0)
    res = await async_client.get(f"/transactions/history/{user_id}")
    assert res.status_code == 200
    txs = res.json()
    assert txs
    assert all(tx["user_id"] == user_id for tx in txs)

###############################################################################
# 4. Test Failed Transactions (GET /transactions/failed and /transactions/failed/{user_id})
###############################################################################
@pytest.mark.asyncio
async def test_failed_transactions(async_client: httpx.AsyncClient):
    user_id = 1104
    await async_client.post("/transaction", json={"user_id": user_id, "amount": -50})
    await wait_for_enrichment(1.0)
    res = await async_client.get("/transactions/failed")
    assert res.status_code == 200
    failed = res.json()
    assert any(tx["user_id"] == user_id for tx in failed)

@pytest.mark.asyncio
async def test_user_failed_transactions(async_client: httpx.AsyncClient):
    user_id = 1105
    await async_client.post("/transaction", json={"user_id": user_id, "amount": -25})
    await wait_for_enrichment(1.0)
    res = await async_client.get(f"/transactions/failed/{user_id}")
    assert res.status_code == 200
    txs = res.json()
    assert txs
    assert all(tx["user_id"] == user_id and tx["status"] == "failed" for tx in txs)

###############################################################################
# 5. Test Fraudulent Transactions (GET /transactions/fraudulent and /transactions/fraudulent/{user_id})
###############################################################################
@pytest.mark.asyncio
async def test_fraudulent_transactions(async_client: httpx.AsyncClient):
    user_id = 1106
    await async_client.post("/transaction", json={"user_id": user_id, "amount": 1})
    await async_client.post("/transaction", json={"user_id": user_id, "amount": 99999})
    await wait_for_enrichment(1.0)
    res = await async_client.get("/transactions/fraudulent")
    assert res.status_code == 200
    frauds = res.json()
    assert any(tx["user_id"] == user_id for tx in frauds)

@pytest.mark.asyncio
async def test_user_fraudulent_transactions(async_client: httpx.AsyncClient):
    user_id = 1107
    await async_client.post("/transaction", json={"user_id": user_id, "amount": 1})
    await async_client.post("/transaction", json={"user_id": user_id, "amount": 88888})
    await wait_for_enrichment(1.0)
    res = await async_client.get(f"/transactions/fraudulent/{user_id}")
    assert res.status_code == 200
    frauds = res.json()
    assert frauds
    assert all(tx["user_id"] == user_id and tx["status"] == "fraud_detected" for tx in frauds)

###############################################################################
# 6. Test Invalid Transaction Data (Malformed Data)
###############################################################################
@pytest.mark.asyncio
async def test_invalid_transaction(async_client: httpx.AsyncClient):
    user_id = 1199
    res = await async_client.post("/transaction", json={"user_id": user_id, "amount": "invalid_amount"})
    assert res.status_code in [400, 422]

###############################################################################
# 7. Test Stress Test: Flood Transactions at Once
###############################################################################
@pytest.mark.asyncio
async def test_flood_transaction_limit(async_client: httpx.AsyncClient):
    user_id = 1110
    tasks = [
        async_client.post("/transaction", json={"user_id": user_id, "amount": i + 1})
        for i in range(105)
    ]
    responses = await asyncio.gather(*tasks)
    for r in responses:
        assert r.status_code in [200, 201]
    await wait_for_enrichment(2.0)
    res = await async_client.get(f"/transactions/fraudulent/{user_id}")
    assert res.status_code == 200
    frauds = res.json()
    assert len(frauds) >= 1
