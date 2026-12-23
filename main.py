from dotenv import load_dotenv
load_dotenv()

from app.CORE.database import db,create_indexes,client,checkpoint_client,DB_NAME
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from API import chat, upload
from contextlib import asynccontextmanager
from langgraph.checkpoint.mongodb import MongoDBSaver
from CORE.graph import g
import os
from mongo_test import router as mongo_router
from app.ROUTES import auth, chats, documents

def create_checkpointer():
    return MongoDBSaver(checkpoint_client, db_name=DB_NAME)


@asynccontextmanager

async def lifespan(app: FastAPI):

    # Your existing MongoDB connection
    app.state.db = db

    # Create indexes
    await create_indexes(db)

    # Chat state is stored in the same MongoDB database (collections: checkpoints, checkpoint_writes)
    checkpointer = create_checkpointer()
    app.state.graph = g.compile(checkpointer=checkpointer)

    yield

    checkpoint_client.close()

app = FastAPI(title="Biology Research Agent", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(chat.router)
app.include_router(upload.router)
app.include_router(auth.router)
app.include_router(chats.router)
app.include_router(documents.router)
app.include_router(mongo_router)

# Mount static folder
static_dir = os.path.join(os.path.dirname(__file__), "static")
if not os.path.exists(static_dir):
    os.makedirs(static_dir)

app.mount("/static", StaticFiles(directory=static_dir), name="static")

@app.get("/")
async def read_index():
    
    return FileResponse(os.path.join(static_dir, "index.html"))