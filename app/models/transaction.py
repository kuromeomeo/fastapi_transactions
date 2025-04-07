from pydantic import BaseModel
from typing import Optional
from datetime import datetime

class TransactionIn(BaseModel):
    user_id: int
    amount: float

class Transaction(BaseModel):
    transaction_id: str
    user_id: int
    amount: float
    status: str = "pending"
    timestamp: str
    processing_time: Optional[float] = None
    total_before: Optional[float] = None
    total_after: Optional[float] = None
    last_transaction_id: Optional[str] = None
    last_amount: Optional[float] = None
    last_timestamp: Optional[datetime] = None
