
import os
from langchain_core.documents import Document
from pinecone_text.sparse import BM25Encoder

from .embeddings import dense_model, create_sparse_model
from .vector_store import  get_pinecone_index


async def retrieve_docs(
    question: str,
    user_id: str,
    db
) -> list[Document]:

    index = get_pinecone_index()

    # Dense query embedding
    dense_vector = dense_model.embed_query(question)

    # Retrieve BM25 parameters from MongoDB
    bm25_record = await db.bm25_models.find_one(
        {"_id": user_id}
    )

    if not bm25_record:
        return []

    sparse_model = create_sparse_model()
    sparse_model.set_params(bm25_record["params"])

    # Sparse query embedding
    sparse_vector = sparse_model.encode_queries([question])[0]

    # Hybrid search
    results = index.query(
        vector=dense_vector,
        sparse_vector=sparse_vector,
        top_k=5,
        include_metadata=True,
        namespace=user_id
    )

    docs = []

    for match in results["matches"]:
        docs.append(
            Document(
                page_content=match["metadata"]["text"],
                metadata={
                    **match["metadata"],
                    "score": match["score"],
                    "id": match["id"]
                }
            )
        )

    return docs