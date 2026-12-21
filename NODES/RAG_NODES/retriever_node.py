from INGESTIONS.retriever import retrieve_docs
from CORE.state import State

async def retriever_node(state: State) -> dict:
    queries = state.get("sub_queries") or [state["topic"]]

    all_docs = []

    for query in queries:
        docs = await retrieve_docs(query)
        all_docs.extend(docs)

    return {"docs": all_docs}