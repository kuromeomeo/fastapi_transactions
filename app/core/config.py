import os
from dotenv import load_dotenv

load_dotenv()

MONGO_URI = os.getenv(
    "MONGO_URI",
    "mongodb://mongodb:27017/transactions"
)
REDIS_URL = os.getenv("REDIS_URL", "redis://redis:6379")
