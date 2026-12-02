import logging
import sys
from fastapi import APIRouter, HTTPException, BackgroundTasks
from app.models.transaction import TransactionIn, Transaction
from app.core.database import get_database
from app.core.redis_client import get_redis
from app.utils.ultis import DateTimeEncoder
from bson import ObjectId
from datetime import datetime, timedelta
import time
import json
from pymongo import errors

# Configure logging
logging.basicConfig(level=logging.INFO, stream=sys.stdout)
logger = logging.getLogger(__name__)

router = APIRouter()

@router.post("/transaction")
async def create_transaction(tx: TransactionIn, background_tasks: BackgroundTasks):
    start_time = time.time()
    logger.info("[START] Transaction processing initiated.")
    logger.info(f"[INPUT] Received transaction data: {tx.dict()}")

    try:
        db = await get_database()

        # --- VALIDATION: Check if the transaction amount is valid ---
        if not (0 < tx.amount < 1_000_000_000):
            logger.warning(f"[VALIDATION] Invalid amount: {tx.amount} for user: {tx.user_id}")
            transaction = Transaction(
                transaction_id=str(ObjectId()),
                user_id=tx.user_id,
                amount=tx.amount,
                status="failed",
                timestamp=datetime.utcnow().isoformat(),
                processing_time=None
            )
            await db.transactions.insert_one(transaction.dict())
            await db.failed_transactions.insert_one(transaction.dict())
            logger.info(f"[FAILURE] Transaction {transaction.transaction_id} failed due to invalid amount.")
            return {
                "message": "Transaction failed due to invalid amount",
                "transaction_id": transaction.transaction_id
            }

        # --- FRAUD CHECK 1: More than 100 transactions in last 10 seconds ---
        logger.debug(f"[FRAUD CHECK 1] User {tx.user_id} with amount {tx.amount}")
        transaction_count = await db.transactions.count_documents({
            "user_id": tx.user_id,
            "timestamp": {"$gt": (datetime.utcnow() - timedelta(seconds=10)).isoformat()}
        })
        logger.debug(f"[FRAUD CHECK 1] Transactions in last 10 seconds: {transaction_count}")

        if transaction_count > 100:
            logger.warning(f"[FRAUD DETECTED] User {tx.user_id} exceeded transaction limit.")
            transaction = Transaction(
                transaction_id=str(ObjectId()),
                user_id=tx.user_id,
                amount=tx.amount,
                status="fraud_detected",
                timestamp=datetime.utcnow().isoformat(),
                processing_time=None
            )
            await db.transactions.insert_one(transaction.dict())
            await db.fraudulent_transactions.insert_one({
                "user_id": tx.user_id,
                "amount": tx.amount,
                "timestamp": datetime.utcnow(),
                "status": "failed",
                "reason": "Too many transactions in the last 10 seconds"
            })
            logger.info(f"[BLOCKED] Transaction {transaction.transaction_id} blocked due to fraud detection.")
            return {
                "message": "Transaction blocked due to fraud detection",
                "transaction_id": transaction.transaction_id
            }

        # --- FRAUD CHECK 2: Amount exceeds 1.5x average of last 100 transactions ---
        logger.debug("[FRAUD CHECK 2] Checking transaction amount vs average.")

        recent_transactions = await db.transactions.find(
            {"user_id": tx.user_id}
        ).sort("timestamp", -1).limit(100).to_list(length=100)

        if recent_transactions:  # Only perform fraud check if there are past transactions
            average_amount = sum(t["amount"] for t in recent_transactions) / len(recent_transactions)
            logger.debug(f"[FRAUD CHECK 2] Average amount = {average_amount:.2f}")

            if tx.amount > average_amount * 1.5:
                logger.warning(f"[FRAUD DETECTED] Amount {tx.amount} > 1.5x average ({average_amount}) for user {tx.user_id}")
                transaction = Transaction(
                    transaction_id=str(ObjectId()),
                    user_id=tx.user_id,
                    amount=tx.amount,
                    status="fraud_detected",
                    timestamp=datetime.utcnow().isoformat(),
                    processing_time=None
                )
                await db.transactions.insert_one(transaction.dict())
                await db.fraudulent_transactions.insert_one({
                    "user_id": tx.user_id,
                    "amount": tx.amount,
                    "timestamp": datetime.utcnow(),
                    "status": "fraud_detected",
                    "reason": "Transaction amount exceeds 1.5x the average"
                })
                logger.info(f"[SUSPICIOUS] Transaction {transaction.transaction_id} flagged.")
                return {
                    "message": "Transaction flagged as suspicious",
                    "transaction_id": transaction.transaction_id
                }
        else:
            logger.info(f"[FRAUD CHECK 2 SKIPPED] No previous transactions for user {tx.user_id}. Proceeding with normal processing.")


        # --- STEP: Insert transaction with 'pending' status ---
        logger.info(f"[CREATE] Creating new transaction for user {tx.user_id} with status 'pending'.")
        transaction = Transaction(
            transaction_id=str(ObjectId()),
            user_id=tx.user_id,
            amount=tx.amount,
            status="pending",
            timestamp=datetime.utcnow().isoformat(),
            processing_time=None
        )
        await db.transactions.insert_one(transaction.dict())

        # --- STEP: Publish transaction to Redis for async processing ---
        redis = await get_redis()
        tx_data = transaction.dict()
        tx_data["start_time"] = start_time

        logger.debug(f"[REDIS PUBLISH] Publishing to Redis channel 'transactions:stream': {tx_data}")
        await redis.publish("transactions:stream", json.dumps(tx_data, cls=DateTimeEncoder))

        # --- STEP: Update status to 'success' after queuing to Redis ---
        end_time = time.time()
        processing_time = end_time - start_time

        transaction.processing_time = processing_time
        transaction.status = "success"

        logger.info(f"[COMPLETE] Updating transaction {transaction.transaction_id} status to 'success'. Processing time: {processing_time:.4f}s")
        await db.transactions.update_one(
            {"transaction_id": transaction.transaction_id},
            {"$set": {
                "status": transaction.status,
                "processing_time": processing_time
            }}
        )

        return {
            "message": "Transaction received",
            "transaction_id": transaction.transaction_id
        }

    except errors.PyMongoError as e:
        logger.error(f"[DB ERROR] MongoDB error: {e}")
        raise HTTPException(status_code=500, detail="Database error")

    except Exception as e:
        logger.error(f"[ERROR] Transaction failed: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Transaction failed. Error: {str(e)}")