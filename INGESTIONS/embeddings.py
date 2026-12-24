import os
from functools import lru_cache

from dotenv import load_dotenv
from langchain_openai import OpenAIEmbeddings
from pinecone import Pinecone

load_dotenv()

SPARSE_MODEL = "pinecone-sparse-english-v0"
SPARSE_BATCH_SIZE = 96  # the model's input limit per request

# Dense embedding model (OpenAI)
dense_model = OpenAIEmbeddings(
    model="text-embedding-3-small",
    api_key=os.getenv("OPENAI_API_KEY")
)


@lru_cache(maxsize=1)  # one client, so connections are reused
def get_pinecone_client():
    return Pinecone(api_key=os.getenv("PINECONE_API_KEY"))


def generate_sparse_embeddings(texts: list, input_type: str) -> list:
    """Sparse vectors from Pinecone. input_type is "passage" for chunks, "query" for questions."""
    pc = get_pinecone_client()
    vectors = []

    for start in range(0, len(texts), SPARSE_BATCH_SIZE):
        result = pc.inference.embed(
            model=SPARSE_MODEL,
            inputs=texts[start:start + SPARSE_BATCH_SIZE],
            parameters={"input_type": input_type, "truncate": "END"}
        )
        vectors.extend(
            {"indices": list(item["sparse_indices"]), "values": list(item["sparse_values"])}
            for item in result
        )

    return vectors


def generate_embeddings(texts: list):
    dense_vectors = dense_model.embed_documents(texts)
    sparse_vectors = generate_sparse_embeddings(texts, "passage")
    return dense_vectors, sparse_vectors
