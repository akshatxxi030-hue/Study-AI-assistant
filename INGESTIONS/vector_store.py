
import os
from dotenv import load_dotenv
from pinecone import Pinecone
from pinecone_text.sparse import BM25Encoder

from INGESTIONS.embeddings import generate_embeddings, create_sparse_model

load_dotenv()

def get_pinecone_index():
    pc = Pinecone(api_key=os.getenv("PINECONE_API_KEY"))
    index_name = os.getenv("PINECONE_INDEX_NAME")

    if not index_name:
        raise ValueError("PINECONE_INDEX_NAME is missing")

    return pc.Index(index_name)


def vector_ids(document_id: str, count: int) -> list:
    # Every vector id starts with its document id, so one document can be deleted by id
    return [f"{document_id}#{i}" for i in range(count)]


def store_embeddings(chunks, user_id: str, document_id: str):
    """Embed the chunks and upsert them into the user's Pinecone namespace.

    Returns the BM25 parameters, which the caller saves in MongoDB.
    """
    texts = [chunk.page_content for chunk in chunks]

    # Fit BM25 on uploaded document chunks
    sparse_model = create_sparse_model()
    sparse_model.fit(texts)

    # Generate dense and sparse embeddings
    dense_vectors, sparse_vectors = generate_embeddings(
        texts,
        sparse_model=sparse_model
    )

    index = get_pinecone_index()
    ids = vector_ids(document_id, len(chunks))

    vectors = []

    for i, chunk in enumerate(chunks):
        vectors.append({
            "id": ids[i],
            "values": dense_vectors[i],
            "sparse_values": sparse_vectors[i],
            "metadata": {
                "text": chunk.page_content,
                **chunk.metadata,
                "document_id": document_id
            }
        })

    # Upload in batches of 100 to stay under Pinecone's request size limit
    for start in range(0, len(vectors), 100):
        index.upsert(vectors=vectors[start:start + 100], namespace=user_id)

    return sparse_model.get_params()


def delete_vectors(user_id: str, document_id: str, chunk_count: int):
    """Delete one document's vectors. Only this user's namespace is touched."""
    index = get_pinecone_index()
    ids = vector_ids(document_id, chunk_count)

    for start in range(0, len(ids), 1000):
        index.delete(ids=ids[start:start + 1000], namespace=user_id)
