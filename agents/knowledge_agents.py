import sys
import os
import faiss
from pathlib import Path

# Fix path for direct execution
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from llama_index.core import (
    VectorStoreIndex, 
    SimpleDirectoryReader, 
    Settings, 
    StorageContext, 
    load_index_from_storage
)
from llama_index.vector_stores.faiss import FaissVectorStore
from llama_index.llms.openai import OpenAI
from llama_index.embeddings.openai import OpenAIEmbedding
from config.config import DOCS_DIR, OPENAI_API_KEY, LLM_MODEL, DATA_DIR

# --- Configuration ---
Settings.llm = OpenAI(model=LLM_MODEL, api_key=OPENAI_API_KEY, temperature=0.1)
Settings.embed_model = OpenAIEmbedding(api_key=OPENAI_API_KEY)

# Define where to save the FAISS index
PERSIST_DIR = DATA_DIR / "storage"

class KnowledgeAssistant:
    def __init__(self):
        self.index = self._initialize_index()
        self.query_engine = self.index.as_query_engine() if self.index else None

    def _initialize_index(self):
        """
        Loads the index from disk if it exists.
        Otherwise, reads documents, creates a FAISS index, and saves it.
        """
        # 1. Check if storage exists
        if not PERSIST_DIR.exists():
            print("--- Creating new Knowledge Base (First Run) ---")
            return self._create_new_index()
        else:
            try:
                print("--- Loading Knowledge Base from Disk ---")
                return self._load_existing_index()
            except Exception as e:
                print(f"Error loading index: {e}")
                print("Fallback: Re-creating index...")
                return self._create_new_index()

    def _create_new_index(self):
        # Check documents
        if not DOCS_DIR.exists():
            print(f"Error: Documents folder not found at {DOCS_DIR}")
            return None

        # Load Docs
        documents = SimpleDirectoryReader(input_dir=str(DOCS_DIR)).load_data()
        print(f"Loaded {len(documents)} document chunks.")

        # Create FAISS Index (d=1536 for OpenAI embeddings)
        d = 1536
        faiss_index = faiss.IndexFlatL2(d)
        vector_store = FaissVectorStore(faiss_index=faiss_index)
        storage_context = StorageContext.from_defaults(vector_store=vector_store)

        # Create LlamaIndex
        index = VectorStoreIndex.from_documents(
            documents, 
            storage_context=storage_context
        )

        # Persist to disk
        PERSIST_DIR.mkdir(parents=True, exist_ok=True)
        index.storage_context.persist(persist_dir=str(PERSIST_DIR))
        print(f"✅ Index saved to {PERSIST_DIR}")
        return index

    def _load_existing_index(self):
        # Load the existing vector store
        vector_store = FaissVectorStore.from_persist_dir(str(PERSIST_DIR))
        storage_context = StorageContext.from_defaults(
            vector_store=vector_store, 
            persist_dir=str(PERSIST_DIR)
        )
        
        # Load the index
        index = load_index_from_storage(storage_context=storage_context)
        print("✅ Index loaded successfully.")
        return index

    def run(self, query: str):
        if not self.query_engine:
            return "Error: Knowledge base is not initialized."
        
        print(f"Searching knowledge base for: {query}")
        response = self.query_engine.query(query)
        return str(response)

# --- Test Block ---
if __name__ == "__main__":
    print("## Starting Optimized Knowledge Agent ##")
    tech_support = KnowledgeAssistant()
    
    # Test 1: Should trigger creation on first run, loading on second run
    q1 = "How do I enable VoLTE?"
    print(f"\nQ: {q1}")
    print(f"A: {tech_support.run(q1)}")