import os
from langchain_community.document_loaders import TextLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.vectorstores import FAISS
from langchain_openai import OpenAIEmbeddings
from config.config import DOCS_DIR, OPENAI_API_KEY, EMBEDDING_MODEL

class DocumentLoader:
    """
    Handles loading text documents and converting them into a FAISS vector store
    for Retrieval Augmented Generation (RAG).
    """
    
    def __init__(self):
        self.embeddings = OpenAIEmbeddings(
            model=EMBEDDING_MODEL, 
            api_key=OPENAI_API_KEY
        )
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=1000,
            chunk_overlap=200
        )

    def get_retriever(self, filename: str):
        """
        Loads a document, splits it, creates a vector index, and returns a retriever.
        
        Args:
            filename (str): The name of the file in the data/documents folder (e.g., "plans.txt")
        """
        file_path = DOCS_DIR / filename
        
        if not file_path.exists():
            raise FileNotFoundError(f"Document not found: {file_path}")
            
        # 1. Load the text
        loader = TextLoader(str(file_path), encoding="utf-8")
        docs = loader.load()
        
        # 2. Split into chunks
        split_docs = self.text_splitter.split_documents(docs)
        
        # 3. Create Vector Store (FAISS)
        # Note: In a production app, we would save/load this index to disk to avoid rebuilding it every time.
        # For this project, building it in-memory on startup is fine and fast enough.
        vector_store = FAISS.from_documents(split_docs, self.embeddings)
        
        # 4. Return as a retriever tool
        return vector_store.as_retriever(search_kwargs={"k": 3})

# Singleton instance
doc_loader = DocumentLoader()