from datetime import datetime, timezone
from uuid import uuid4

from fastapi import HTTPException
from pymongo import DESCENDING, ReturnDocument
from pymongo.errors import DuplicateKeyError

from app.MODELS.chat import create_chat_document


def thread_config(user_id: str, chat_id: str) -> dict:
    # The user id is part of the thread id, so a chat id only reaches your own history
    return {"configurable": {"thread_id": f"{user_id}:{chat_id}"}}


def extract_answer(values: dict) -> str:
    return (values.get("final_answer") or values.get("answer")
            or values.get("merged_md") or values.get("final") or "")


async def create_chat(user_id: str, title: str, db):
    chat = create_chat_document(str(uuid4()), user_id, title)
    await db.chats.insert_one(chat)
    return chat


async def list_chats(user_id: str, skip: int, limit: int, db):
    cursor = db.chats.find({"user_id": user_id}).sort("updated_at", DESCENDING).skip(skip).limit(limit)
    items = await cursor.to_list(length=limit)
    total = await db.chats.count_documents({"user_id": user_id})
    return {"items": items, "total": total}


async def get_chat(user_id: str, chat_id: str, db):
    # user_id is part of the query, so another user's chat looks like it does not exist
    chat = await db.chats.find_one({"_id": chat_id, "user_id": user_id})
    if not chat:
        raise HTTPException(status_code=404, detail="Chat not found")
    return chat


async def get_or_create_chat(user_id: str, chat_id: str, first_message: str, db):
    """Used by POST /chat: open the chat, or create it the first time its id is used."""
    chat = await db.chats.find_one({"_id": chat_id, "user_id": user_id})

    if chat:
        await db.chats.update_one({"_id": chat_id}, {"$set": {"updated_at": datetime.now(timezone.utc)}})
        return

    try:
        title = first_message.strip()[:50] or "New chat"
        await db.chats.insert_one(create_chat_document(chat_id, user_id, title))
    except DuplicateKeyError:
        # The id is already used by another user
        raise HTTPException(status_code=404, detail="Chat not found")


async def get_messages(graph, user_id: str, chat_id: str) -> list:
    """Rebuild the conversation from LangGraph checkpoints.

    LangGraph overwrites the state every turn, so the checkpoint saved when a run
    finishes (it has no "next" step) is where each question and answer can be found.
    """
    config = thread_config(user_id, chat_id)
    history = [state async for state in graph.aget_state_history(config)]  # newest first
    messages = []

    for state in reversed(history):
        if state.next or not state.values.get("topic"):
            continue
        messages.append({"role": "user", "content": state.values["topic"]})
        messages.append({"role": "assistant", "content": extract_answer(state.values)})

    # A run that is waiting for the user's choice has a question but no answer yet
    if history and history[0].next and history[0].values.get("topic"):
        messages.append({"role": "user", "content": history[0].values["topic"]})

    return messages


async def get_chat_history(user_id: str, chat_id: str, graph, db):
    chat = await get_chat(user_id, chat_id, db)
    chat["messages"] = await get_messages(graph, user_id, chat_id)
    return chat




async def delete_chat(user_id: str, chat_id: str, graph, db):
    await get_chat(user_id, chat_id, db)

    # LangGraph's own method removes the checkpoints. It runs first: if it fails the
    # chat is still listed and the user can try again.
    await graph.checkpointer.adelete_thread(f"{user_id}:{chat_id}")
    await db.chats.delete_one({"_id": chat_id, "user_id": user_id})
