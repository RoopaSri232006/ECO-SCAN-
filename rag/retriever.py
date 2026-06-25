import os
from langchain_chroma import Chroma
from langchain_huggingface import HuggingFaceEmbeddings

# Set paths relative to this file
BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
DB_DIR = os.path.join(BASE_DIR, 'static', 'vector_db')

_embeddings = None
_db = None

def get_embeddings():
    global _embeddings
    if _embeddings is None:
        print("Loading HuggingFace embeddings for retriever...")
        try:
            _embeddings = HuggingFaceEmbeddings(
                model_name="sentence-transformers/all-MiniLM-L6-v2",
                model_kwargs={'device': 'cpu'}
            )
        except Exception as e:
            print(f"Error loading embedding model in retriever: {e}")
            raise e
    return _embeddings

def get_db():
    global _db
    if _db is None:
        if not os.path.exists(DB_DIR) or len(os.listdir(DB_DIR)) == 0:
            print("Chroma database directory is empty or does not exist.")
            return None
        try:
            _db = Chroma(
                persist_directory=DB_DIR,
                embedding_function=get_embeddings()
            )
        except Exception as e:
            print(f"Error loading Chroma DB: {e}")
            _db = None
    return _db

def retrieve_context(query: str, k: int = 4) -> str:
    db = get_db()
    if db is None:
        print("Warning: Database not available, returning empty context.")
        return ""
    
    print(f"Retrieving context for query: '{query}'")
    try:
        docs = db.similarity_search(query, k=k)
        context_parts = []
        for doc in docs:
            source = doc.metadata.get('source', 'unknown source')
            context_parts.append(f"[Source: {source}]\n{doc.page_content}")
        
        return "\n\n".join(context_parts)
    except Exception as e:
        print(f"Error retrieving context: {e}")
        return ""
