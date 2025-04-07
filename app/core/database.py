from motor.motor_asyncio import AsyncIOMotorClient
from app.core.config import MONGO_URI

class DataBase:
    client: AsyncIOMotorClient = None

db = DataBase()

async def get_database() -> AsyncIOMotorClient:
    return db.client["transactions"]

async def connect_to_mongo():
    db.client = AsyncIOMotorClient(
        MONGO_URI  
    )
    db.client["transactions"].transactions.create_index("transaction_id", unique=True)
    print("MongoDB connection established")

async def close_mongo_connection():
    db.client.close()
    print("MongoDB connection closed")