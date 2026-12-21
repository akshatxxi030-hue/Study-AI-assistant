import os
import httpx
from langchain_core.documents import Document
from CORE.state import State


from CONFIG.jina_config import rerank_docs

async def reranker_node(state: State):

    docs = state["docs"]

    reranked_docs = await rerank_docs(
        question=state["topic"],
        docs=docs,
        top_n=5
    )

    return {"reranked_docs": reranked_docs}