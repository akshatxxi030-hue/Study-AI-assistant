import os
from pymongo import AsyncMongoClient
from dotenv import load_dotenv
import certifi
load_dotenv()
from app.SCHEMAS.auth_schemas import settings
client = AsyncMongoClient(
    settings.MONGO_URI,
    tlsCAFile=certifi.where()
)

db = client["study_ai"]

async def create_indexes(db):
    await db.users.create_index(
        "email",
        unique=True
    )