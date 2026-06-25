import os
import glob
import shutil
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_chroma import Chroma
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_core.documents import Document

# Set paths relative to this file
BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
KNOWLEDGE_BASE_DIR = os.path.join(BASE_DIR, 'knowledge_base')
DB_DIR = os.path.join(BASE_DIR, 'static', 'vector_db')

def create_vector_db():
    print(f"Loading documents from: {KNOWLEDGE_BASE_DIR}")
    if not os.path.exists(KNOWLEDGE_BASE_DIR):
        print(f"Error: Knowledge base directory {KNOWLEDGE_BASE_DIR} does not exist.")
        return False

    # Read text files
    documents = []
    text_files = glob.glob(os.path.join(KNOWLEDGE_BASE_DIR, "*.txt"))
    
    if not text_files:
        print("No text files found in the knowledge base.")
        return False
        
    for file_path in text_files:
        print(f"Reading file: {file_path}")
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                content = f.read().strip()
                if not content:
                    print(f"Warning: File {file_path} is empty, skipping.")
                    continue
                doc = Document(
                    page_content=content,
                    metadata={"source": os.path.basename(file_path)}
                )
                documents.append(doc)
        except Exception as e:
            print(f"Error reading {file_path}: {e}")

    if not documents:
        print("No documents successfully loaded.")
        return False

    # Split text into chunks
    print("Splitting documents into chunks...")
    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=500,
        chunk_overlap=50,
        length_function=len
    )
    chunks = text_splitter.split_documents(documents)
    print(f"Generated {len(chunks)} chunks.")

    # Load local embeddings
    print("Loading HuggingFace embeddings model (sentence-transformers/all-MiniLM-L6-v2)...")
    try:
        embeddings = HuggingFaceEmbeddings(
            model_name="sentence-transformers/all-MiniLM-L6-v2",
            model_kwargs={'device': 'cpu'}
        )
    except Exception as e:
        print(f"Error loading embedding model: {e}")
        return False

    # Initialize Chroma Vector DB
    print(f"Saving vector database to {DB_DIR}...")
    
    # Clean previous db if exists
    if os.path.exists(DB_DIR):
        print("Cleaning up old database files...")
        try:
            shutil.rmtree(DB_DIR)
        except Exception as e:
            print(f"Could not delete old db folder: {e}")
            
    try:
        db = Chroma.from_documents(
            documents=chunks,
            embedding=embeddings,
            persist_directory=DB_DIR
        )
        print("Vector database successfully built and persisted!")
        return True
    except Exception as e:
        print(f"Error building vector database: {e}")
        return False

if __name__ == "__main__":
    create_vector_db()
