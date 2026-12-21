
import os
from langchain_core.documents import Document
from pinecone_text.sparse import BM25Encoder

from .embeddings import dense_model, create_sparse_model
from .vector_store import BM25_PARAMS_PATH, get_pinecone_index


async def retrieve_docs(question: str) -> list[Document]:

    # Connect to Pinecone
    index = get_pinecone_index()

    # Generate dense query vector
    dense_vector = dense_model.embed_query(question)

    # Load fitted BM25 parameters
    if not os.path.exists(BM25_PARAMS_PATH):
        return []

    sparse_model = create_sparse_model().load(BM25_PARAMS_PATH)

    # Generate sparse query vector
    sparse_vector = sparse_model.encode_queries([question])[0]

    # Perform hybrid search
    results = index.query(
        vector=dense_vector,
        sparse_vector=sparse_vector,
        top_k=5,
        include_metadata=True
    )

    # Convert results into LangChain Documents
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
