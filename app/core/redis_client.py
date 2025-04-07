import aioredis
from app.core.config import REDIS_URL

redis = None

async def get_redis():
    global redis
    if not redis:
        try:
            redis = await aioredis.from_url(REDIS_URL, decode_responses=True)
        except Exception as e:
            print("Error connecting to Redis:", e)
            raise e
    return redis
