import os
from functools import lru_cache

from INGESTIONS.embeddings import generate_embeddings, get_pinecone_client

# These must match the field names in your index schema
DENSE_FIELD = "embedding"
SPARSE_FIELD = "sparse_embedding"
TEXT_FIELD = "chunk_text"


@lru_cache(maxsize=1)  # creating the handle looks up the index host over the network
def get_pinecone_index():
    index_name = os.getenv("PINECONE_INDEX_NAME")

    if not index_name:
        raise ValueError("PINECONE_INDEX_NAME is missing")

    return get_pinecone_client().index(index_name)


def vector_ids(document_id: str, count: int) -> list[str]:
    # Every record id starts with its document id, so one document can be deleted by id
    return [f"{document_id}#{i}" for i in range(count)]


def store_embeddings(chunks, user_id: str, document_id: str) -> None:
    """Store each chunk's dense and sparse vector together in the user's Pinecone namespace."""
    texts = [chunk.page_content for chunk in chunks]
    dense_vectors, sparse_vectors = generate_embeddings(texts)
    ids = vector_ids(document_id, len(chunks))
    documents = []

    for i, chunk in enumerate(chunks):
        doc = {
            **{k: v for k, v in chunk.metadata.items() if v is not None},
            "_id": ids[i],
            DENSE_FIELD: dense_vectors[i],
            TEXT_FIELD: chunk.page_content,
            "document_id": document_id,
        }
        # Skip empty sparse vectors
        if sparse_vectors[i]["indices"]:
            doc[SPARSE_FIELD] = sparse_vectors[i]
        documents.append(doc)

    index = get_pinecone_index()

    # Upload in batches of 100 to stay under Pinecone's request size limit
    for start in range(0, len(documents), 100):
        index.documents.upsert(documents=documents[start:start + 100], namespace=user_id)


def delete_vectors(user_id: str, document_id: str, chunk_count: int):
    """Delete one document's records. Only this user's namespace is touched."""
    index = get_pinecone_index()
    ids = vector_ids(document_id, chunk_count)

    # Delete accepts up to 1,000 IDs per request
    for start in range(0, len(ids), 1000):
        index.documents.delete(ids=ids[start:start + 1000], namespace=user_id)


def check_local_database(user_id: str) -> bool:
    index = get_pinecone_index()

    stats = index.describe_index_stats()

    namespace_stats = stats.namespaces.get(user_id)

    return namespace_stats is not None and namespace_stats.vector_count > 0