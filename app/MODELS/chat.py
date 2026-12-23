from datetime import datetime, timezone

DEFAULT_CHAT_TITLE = "New chat"


def create_chat_document(chat_id: str, user_id: str, title: str = DEFAULT_CHAT_TITLE):
    now = datetime.now(timezone.utc)
    return {
        "_id": chat_id,
        "user_id": user_id,
        "title": title,
        "created_at": now,
        "updated_at": now
    }
