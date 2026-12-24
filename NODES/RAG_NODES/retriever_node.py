import asyncio
from INGESTIONS.retriever import retrieve_docs
from CORE.state import State

async def retriever_node(state: State) -> dict:
    queries = state.get("sub_queries") or [state["topic"]]

    # Search all sub-queries at the same time instead of one after another
    results = await asyncio.gather(*(retrieve_docs(q, state["user_id"]) for q in queries))
    all_docs = [doc for docs in results for doc in docs]

    return {"docs": all_docs}