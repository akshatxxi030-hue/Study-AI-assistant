# api/chat.py
from fastapi import APIRouter,Request,Depends,HTTPException
from langgraph.types import Command
import uuid
from CORE.schemas import ChatRequest,ResumeRequest
from app.SERVICES.auth_service import get_current_user
from app.SERVICES.chat_service import thread_config, extract_answer, get_or_create_chat, get_chat, get_messages

router = APIRouter()


@router.post("/chat")
async def chat(req: ChatRequest,request:Request,current_user: dict = Depends(get_current_user)):
    graph = request.app.state.graph
    user_id = current_user["_id"]
    session_id = req.session_id or str(uuid.uuid4())

    # Saves the chat in MongoDB the first time, and rejects chats owned by someone else
    await get_or_create_chat(user_id, session_id, req.message, request.app.state.db)
    config = thread_config(user_id, session_id)

    result = await graph.ainvoke({"topic": req.message, "user_id": user_id}, config=config)

    if "__interrupt__" in result:
        return {
            "session_id": session_id,
            "needs_input": True,
            "question": result["__interrupt__"][0].value
        }

    return {
        "session_id": session_id,
        "needs_input": False,
        "answer": extract_answer(result)
    }


@router.post("/resume")
async def resume(req: ResumeRequest,request:Request,current_user: dict = Depends(get_current_user)):
    graph = request.app.state.graph
    user_id = current_user["_id"]

    await get_chat(user_id, req.session_id, request.app.state.db)   # 404 if not yours
    config = thread_config(user_id, req.session_id)

    state = await graph.aget_state(config)
    if not state.next:
        raise HTTPException(status_code=404, detail="No paused session found")

    result = await graph.ainvoke(Command(resume=req.choice), config=config)

    if "__interrupt__" in result:
        return {
            "session_id": req.session_id,
            "needs_input": True,
            "question": result["__interrupt__"][0].value
        }

    return {
        "session_id": req.session_id,
        "needs_input": False,
        "answer": extract_answer(result)
    }


# The current frontend uses this one. New code should use GET /chats/{chat_id}.
@router.get("/history/{session_id}")
async def get_history(session_id: str, request: Request, current_user: dict = Depends(get_current_user)):
    user_id = current_user["_id"]

    try:
        await get_chat(user_id, session_id, request.app.state.db)
    except HTTPException:
        return {"session_id": session_id, "has_history": False}

    messages = await get_messages(request.app.state.graph, user_id, session_id)
    if not messages:
        return {"session_id": session_id, "has_history": False}

    last_question = [m for m in messages if m["role"] == "user"][-1]["content"]
    answers = [m["content"] for m in messages if m["role"] == "assistant"]
    questions = [m for m in messages if m["role"] == "user"]
    return {
        "session_id": session_id,
        "topic": last_question,
        "answer": answers[-1] if len(answers) == len(questions) else "",
        "has_history": True
    }
