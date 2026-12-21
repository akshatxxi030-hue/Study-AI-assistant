
import os
import hashlib
from dotenv import load_dotenv
from pinecone import Pinecone
from pinecone_text.sparse import BM25Encoder

from INGESTIONS.embeddings import generate_embeddings, create_sparse_model

load_dotenv()

BM25_PARAMS_PATH = "bm25_params.json"


def get_pinecone_index():
    pc = Pinecone(api_key=os.getenv("PINECONE_API_KEY"))
    index_name = os.getenv("PINECONE_INDEX_NAME")

    if not index_name:
        raise ValueError("PINECONE_INDEX_NAME is missing")

    return pc.Index(index_name)


def store_embeddings(chunks):

    texts = [chunk.page_content for chunk in chunks if chunk.page_content.strip()]

    if not texts:
        return None

    # Fit BM25 on uploaded document chunks
    sparse_model = create_sparse_model()
    sparse_model.fit(texts)

    # Save BM25 parameters for later retrieval
    sparse_model.dump(BM25_PARAMS_PATH)

    # Generate dense and sparse embeddings
    dense_vectors, sparse_vectors = generate_embeddings(
        texts,
        sparse_model=sparse_model
    )

    index = get_pinecone_index()

    vectors = []

    non_empty_chunks = [
        chunk for chunk in chunks if chunk.page_content.strip()
    ]

    for i, chunk in enumerate(non_empty_chunks):

        chunk_id = hashlib.md5(
            f"{chunk.metadata.get('source')}-{chunk.metadata.get('page')}-{i}".encode()
        ).hexdigest()

        vectors.append({
            "id": chunk_id,
            "values": dense_vectors[i],
            "sparse_values": sparse_vectors[i],
            "metadata": {
                "text": chunk.page_content,
                **chunk.metadata
            }
        })

    # Upload vectors to Pinecone
    index.upsert(vectors=vectors)

    return index

