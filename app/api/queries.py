from fastapi import APIRouter, HTTPException
from app.core.database import get_database
from app.utils.ultis import serialize_transaction
import logging

router = APIRouter()
logger = logging.getLogger(__name__)

@router.get("/totals")
async def get_totals():
    """
    Get the total amount of successful transactions for each user.
    """
    db = await get_database()
    logger.info("Getting total amount of successful transactions for each user.")

    pipeline = [
        {"$match": {"status": "success"}},  # Only pick successful transactions
        {"$group": {"_id": "$user_id", "total_amount": {"$sum": "$amount"}}}  # Group by user
    ]

    result = []
    async for doc in db.transactions.aggregate(pipeline):
        logger.debug(f"User {doc['_id']} total amount: {doc['total_amount']}")
        result.append({"user_id": doc["_id"], "total_amount": doc["total_amount"]})
    return result

@router.get("/transactions/history")
async def get_transactions_history():
    """
    Get the full transaction history.
    """
    db = await get_database()
    logger.info("Getting all transaction history.")
    result = [serialize_transaction(doc) async for doc in db.transactions.find()]
    return result

@router.get("/transactions/history/{user_id}")
async def get_user_transactions(user_id: int):
    """
    Get transaction history for one user.
    """
    db = await get_database()
    logger.info(f"Getting transaction history for user {user_id}.")
    result = [serialize_transaction(doc) async for doc in db.transactions.find({"user_id": user_id})]
    return result

@router.get("/transactions/failed")
async def get_failed_transactions():
    """
    Get all transactions that failed.
    """
    db = await get_database()
    logger.info("Getting all failed transactions.")
    result = [serialize_transaction(doc) async for doc in db.transactions.find({"status": "failed"})]
    return result

@router.get("/transactions/failed/{user_id}")
async def get_user_failed_transactions(user_id: int):
    """
    Get failed transactions for one user.
    """
    db = await get_database()
    logger.info(f"Getting failed transactions for user {user_id}.")
    result = [serialize_transaction(doc) async for doc in db.transactions.find({"user_id": user_id, "status": "failed"})]
    return result

@router.get("/transactions/fraudulent")
async def get_fraudulent_transactions():
    """
    Get all transactions marked as fraud.
    """
    db = await get_database()
    logger.info("Getting all fraudulent transactions.")
    result = [serialize_transaction(doc) async for doc in db.transactions.find({"status": "fraud_detected"})]
    return result

@router.get("/transactions/fraudulent/{user_id}")
async def get_user_fraudulent_transactions(user_id: int):
    """
    Get fraudulent transactions for one user.
    """
    db = await get_database()
    logger.info(f"Getting fraudulent transactions for user {user_id}.")
    result = [serialize_transaction(doc) async for doc in db.transactions.find({"user_id": user_id, "status": "fraud_detected"})]
    return result


@router.get("/transactions/{transaction_id}", responses={404: {"description": "Transaction not found"}})
async def get_transaction(transaction_id: str):
    """Look up a transaction by the ID returned when it was submitted."""
    db = await get_database()
    transaction = await db.transactions.find_one({"transaction_id": transaction_id})
    if transaction is None:
        raise HTTPException(status_code=404, detail="Transaction not found")
    return serialize_transaction(transaction)
