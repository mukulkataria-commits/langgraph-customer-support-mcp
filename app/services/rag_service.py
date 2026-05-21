import os
from langchain_community.vectorstores import Chroma
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_text_splitters import CharacterTextSplitter

# 1. Setup local embeddings (This runs on your CPU, no API key needed)
embeddings = HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")

def initialize_rag():
    """Reads the manual, splits it, and saves it to a vector database."""
    manual_path = "data/product_manual.txt"
    if not os.path.exists(manual_path):
        return None
        
    with open(manual_path, "r", encoding="utf-8") as f:
        text = f.read()
        
    # Split the manual into smaller pieces (chunks)
    text_splitter = CharacterTextSplitter(chunk_size=200, chunk_overlap=20)
    chunks = text_splitter.split_text(text)
    
    # Create the Vector Database in memory
    vectorstore = Chroma.from_texts(
        texts=chunks, 
        embedding=embeddings,
        collection_name="product_manual"
    )
    return vectorstore

# Initialize it once
vector_db = initialize_rag()

def query_rag(query: str) -> str:
    """Search for the most relevant info in the manual."""
    if not vector_db:
        return "Manual not found."
        
    # Find the top 2 most relevant chunks
    docs = vector_db.similarity_search(query, k=2)
    
    context = "\n".join([doc.page_content for doc in docs])
    return context
