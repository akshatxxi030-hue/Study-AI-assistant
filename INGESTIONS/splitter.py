from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.retrievers import BM25Retriever


def split_text(documents):
    splitter=RecursiveCharacterTextSplitter(
        chunk_size=1500,
        chunk_overlap=200
        )
        
    chunks=splitter.split_documents(documents)
    
    return chunks
