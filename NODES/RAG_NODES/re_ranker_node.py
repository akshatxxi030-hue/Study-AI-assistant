import os
import httpx
from langchain_core.documents import Document
from CORE.state import State
from CORE.schemas import EvidenceItem


async def rerank_docs(question, docs):

    if not docs:
        return []

    documents = [
        doc.page_content if isinstance(doc, Document) else doc["chunk_text"]
        for doc in docs
    ]

    payload = {
        "model": "jina-reranker-v3.5",
        "query": question,
        "documents": documents,
        "top_n": min(5, len(documents)),
        "return_documents": False
    }

    headers = {
        "Authorization": f"Bearer {os.getenv('JINA_API_KEY')}",
        "Content-Type": "application/json"
    }

    async with httpx.AsyncClient(timeout=30.0) as client:

        response = await client.post(
            "https://api.jina.ai/v1/rerank",
            json=payload,
            headers=headers
        )

        response.raise_for_status()
        results = response.json()["results"]

    reranked_docs = []

    for result in results:

        original_doc = docs[result["index"]]

        if isinstance(original_doc, Document):
            page_content = original_doc.page_content
            metadata = original_doc.metadata
        else:
            page_content = original_doc["chunk_text"]
            metadata = {
                key: value
                for key, value in original_doc.items()
                if key != "chunk_text"
            }

        reranked_docs.append(
            Document(
                page_content=page_content,
                metadata={
                    **metadata,
                    "rerank_score": result["relevance_score"]
                }
            )
        )

    return reranked_docs


async def reranker_node(state: State) -> dict:

    docs = state["docs"]

    reranked_docs = await rerank_docs(
        question=state["topic"],
        docs=docs
    )

    # Convert reranked documents into EvidenceItem
    evidence = []

    evidence = []

    evidence = []

    for doc in reranked_docs:
        evidence.append(
        EvidenceItem(
            content=doc.page_content,
            title=doc.metadata.get("title", "Uploaded Document"),
            source=doc.metadata.get("source", "Uploaded Document"),
            url=doc.metadata.get("url", ""),
            published_at=doc.metadata.get("published_at", ""),
            needs_web_fallback=False
        )
    )
    return {
        "reranked_docs": reranked_docs,
        "evidence": evidence
    }



def route_after_rerank(state: State) -> str:

    if state["rag_complexity"] == "simple":
        return "basic_rag"

    return "evaluator"