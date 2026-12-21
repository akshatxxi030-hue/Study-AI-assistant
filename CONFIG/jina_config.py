import os
import httpx
from langchain_core.documents import Document


import os
import httpx
from langchain_core.documents import Document


import os
import httpx
from langchain_core.documents import Document


async def rerank_docs(question, docs, top_n=5):

    if not docs:
        return []

    documents = [doc.page_content for doc in docs]

    payload = {
        "model": "jina-reranker-v3.5",
        "query": question,
        "documents": documents,
        "top_n": min(top_n, len(documents)),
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

        reranked_docs.append(
            Document(
                page_content=original_doc.page_content,
                metadata={
                    **original_doc.metadata,
                    "rerank_score": result["relevance_score"]
                }
            )
        )

    return reranked_docs