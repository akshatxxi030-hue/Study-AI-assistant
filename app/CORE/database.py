import os
from pymongo import AsyncMongoClient, MongoClient
from dotenv import load_dotenv
import certifi
load_dotenv()
from app.SCHEMAS.auth_schemas import settings
client = AsyncMongoClient(
    settings.MONGO_URI,
    tlsCAFile=certifi.where(),
    tz_aware=True
)

DB_NAME = "study_ai"
db = client[DB_NAME]

# LangGraph's MongoDB checkpointer needs the synchronous client (it runs in a thread pool)
checkpoint_client = MongoClient(
    settings.MONGO_URI,
    tlsCAFile=certifi.where()
)

async def create_indexes(db):
    await db.users.create_index(
        "email",
        unique=True
    )
    await db.otps.create_index("expires_at", expireAfterSeconds=0)
    await db.rate_limits.create_index("expires_at", expireAfterSeconds=0)
    await db.refresh_tokens.create_index("expires_at", expireAfterSeconds=0)
    await db.refresh_tokens.create_index("user_id")
    await db.chats.create_index([("user_id", 1), ("updated_at", -1)])
    await db.documents.create_index([("user_id", 1), ("created_at", -1)])
