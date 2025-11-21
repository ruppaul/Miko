import os
from typing import List
from langchain_community.document_loaders import PyPDFLoader
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_community.embeddings import SentenceTransformerEmbeddings
from langchain_community.vectorstores import Chroma

# Persistence directory for ChromaDB
CHROMA_DB_DIR = "./chroma_db"

# Initialize Embeddings (using a local model to avoid API keys for now)
embeddings = SentenceTransformerEmbeddings(model_name="all-MiniLM-L6-v2")

def get_vector_store():
    return Chroma(persist_directory=CHROMA_DB_DIR, embedding_function=embeddings)

def process_document(file_path: str, machine_id: int):
    """
    Loads a PDF, splits it, and adds it to the vector store with metadata.
    """
    loader = PyPDFLoader(file_path)
    documents = loader.load()
    
    # Split text
    text_splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=200)
    texts = text_splitter.split_documents(documents)
    
    # Add metadata
    for doc in texts:
        doc.metadata["machine_id"] = machine_id
        doc.metadata["source"] = os.path.basename(file_path)

    # Index
    vector_store = get_vector_store()
    vector_store.add_documents(texts)
    vector_store.persist()
    
    return len(texts)

def query_knowledge_base(query: str, machine_id: int, k: int = 3):
    """
    Searches the vector store for context relevant to the query and machine.
    """
    vector_store = get_vector_store()
    
    # Filter by machine_id to only search relevant manuals
    results = vector_store.similarity_search(
        query, 
        k=k,
        filter={"machine_id": machine_id}
    )
    return results
