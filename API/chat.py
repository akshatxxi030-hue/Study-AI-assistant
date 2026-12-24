# api/chat.py
from fastapi import APIRouter,Request,Depends,HTTPException
from langgraph.types import Command
import json
import logging
import uuid
from fastapi.responses import StreamingResponse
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


# --- Streaming (Server-Sent Events) ---
# Only these nodes write text the user reads. Other LLM calls are internal JSON.
ANSWER_NODES = {"direct_answer", "worker"}


def sse(data: dict) -> str:
    return f"data: {json.dumps(data)}\n\n"


def chunk_text(content) -> str:
    if isinstance(content, str):
        return content
    return "".join(part.get("text", "") for part in content if isinstance(part, dict))


async def run_events(graph, graph_input, config, session_id):
    yield sse({"type": "session", "session_id": session_id})
    try:
        async for mode, data in graph.astream(graph_input, config=config, stream_mode=["tasks", "messages"]):
            if mode == "tasks":
                # A task is reported twice: when it starts and when it finishes
                status = "running" if "input" in data else "failed" if data.get("error") else "done"
                yield sse({"type": "node", "id": data["id"], "node": data["name"], "status": status})
            else:
                chunk, meta = data
                text = chunk_text(chunk.content)
                if text and meta.get("langgraph_node") in ANSWER_NODES:
                    # "part" separates the workers, which write at the same time
                    yield sse({"type": "token", "part": meta.get("langgraph_checkpoint_ns", ""), "text": text})

        state = await graph.aget_state(config)
        if state.interrupts:
            yield sse({"type": "done", "session_id": session_id, "needs_input": True,
                       "question": state.interrupts[0].value})
        else:
            yield sse({"type": "done", "session_id": session_id, "needs_input": False,
                       "answer": extract_answer(state.values)})
    except Exception:
        logging.getLogger(__name__).exception("Streaming run failed")
        yield sse({"type": "error", "detail": "The answer could not be completed. Please try again."})


def stream_response(events):
    # no-transform stops proxies from compressing, and therefore buffering, the stream
    return StreamingResponse(events, media_type="text/event-stream",
                             headers={"Cache-Control": "no-cache, no-transform", "X-Accel-Buffering": "no"})


@router.post("/chat/stream")
async def chat_stream(req: ChatRequest, request: Request, current_user: dict = Depends(get_current_user)):
    user_id = current_user["_id"]
    session_id = req.session_id or str(uuid.uuid4())
    await get_or_create_chat(user_id, session_id, req.message, request.app.state.db)

    return stream_response(run_events(
        request.app.state.graph, {"topic": req.message, "user_id": user_id},
        thread_config(user_id, session_id), session_id
    ))


@router.post("/resume/stream")
async def resume_stream(req: ResumeRequest, request: Request, current_user: dict = Depends(get_current_user)):
    graph = request.app.state.graph
    user_id = current_user["_id"]
    await get_chat(user_id, req.session_id, request.app.state.db)
    config = thread_config(user_id, req.session_id)

    if not (await graph.aget_state(config)).next:
        raise HTTPException(status_code=404, detail="No paused session found")

    return stream_response(run_events(graph, Command(resume=req.choice), config, req.session_id))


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
