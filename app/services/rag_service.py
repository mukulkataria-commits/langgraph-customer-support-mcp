import os

_embeddings = None
_vector_db = None

def get_embeddings():
    global _embeddings
    if _embeddings is None:
        print("Initializing HuggingFace Embeddings (all-MiniLM-L6-v2)...")
        from langchain_huggingface import HuggingFaceEmbeddings
        _embeddings = HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")
    return _embeddings

def get_vector_db():
    global _vector_db
    if _vector_db is None:
        print("Initializing Vector Database (Chroma)...")
        _vector_db = initialize_rag()
    return _vector_db

def initialize_rag():
    """
    Reads the manual and performs Semantic/Structure-based chunking (Question 49).
    Splits text by paragraph headers/newlines (\n\n) to preserve context continuity.
    """
    manual_path = "data/product_manual.txt"
    if not os.path.exists(manual_path):
        print(f"Manual not found at: {manual_path}")
        return None
        
    with open(manual_path, "r", encoding="utf-8") as f:
        text = f.read()
        
    # Semantic chunking: split by paragraphs to keep logical groups intact
    paragraphs = text.split("\n\n")
    chunks = [p.strip() for p in paragraphs if p.strip()]
    
    # Lazy imports to speed up server boot
    from langchain_community.vectorstores import Chroma
    
    # Create the Vector Database in memory
    vectorstore = Chroma.from_texts(
        texts=chunks, 
        embedding=get_embeddings(),
        collection_name="product_manual"
    )
    return vectorstore

def query_rag(query: str) -> str:
    """
    Search for the most relevant info using Retrieve-and-Re-rank strategy (Question 33).
    Fetches the top 5 candidates and re-ranks them to select the top 2.
    """
    db = get_vector_db()
    if not db:
        return "Manual not found."
        
    # 1. Retrieval Phase: Fetch top 5 candidates (k=5)
    candidates = db.similarity_search(query, k=5)
    if not candidates:
        return ""
        
    # 2. Re-ranking Phase: Score each chunk based on exact match intersection & domain term boots
    query_lower = query.lower()
    query_words = set(query_lower.split())
    
    def score_chunk(doc):
        content_lower = doc.page_content.lower()
        # Word overlap score
        overlap = sum(1 for w in query_words if w in content_lower)
        # Domain boost logic (matches key problem indicators)
        boosts = ["crash", "resolution", "premium", "buffer", "policy", "loyalty"]
        boost_score = sum(2 for b in boosts if b in content_lower and b in query_lower)
        return overlap + boost_score

    # Sort candidates by relevance score in descending order
    ranked_candidates = sorted(candidates, key=score_chunk, reverse=True)
    
    # 3. Selection Phase: Pick the top 2 best chunks
    top_chunks = ranked_candidates[:2]
    
    context = "\n\n".join([doc.page_content for doc in top_chunks])
    return context

