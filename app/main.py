from fastapi import FastAPI
from app.api import transactions, queries
from app.services import worker
from app.core.database import connect_to_mongo, close_mongo_connection
import asyncio

app = FastAPI()
app.include_router(transactions.router)
app.include_router(queries.router)

@app.on_event("startup")
async def startup_event():
    await connect_to_mongo()
    asyncio.create_task(worker.start_worker())

@app.on_event("shutdown")
async def shutdown_db_client():
    await close_mongo_connection()