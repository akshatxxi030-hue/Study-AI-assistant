
import os
from dotenv import load_dotenv
from langchain_openai import OpenAIEmbeddings
from pinecone_text.sparse import BM25Encoder

load_dotenv()

# Dense embedding model
dense_model = OpenAIEmbeddings(
    model="text-embedding-3-small",
    api_key=os.getenv("OPENAI_API_KEY")
)


# Create BM25 model
def create_sparse_model():
    return BM25Encoder()


# Generate dense and sparse embeddings
def generate_embeddings(texts, sparse_model=None):

    dense_vectors = dense_model.embed_documents(texts)

    if sparse_model is None:
        sparse_model = create_sparse_model()

    sparse_vectors = sparse_model.encode_documents(texts)

    return dense_vectors, sparse_vectors
