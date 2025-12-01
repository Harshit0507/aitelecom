import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Base Directory
BASE_DIR = Path(__file__).parent.parent

# Database Paths
DB_NAME = "telecom.db"
DB_PATH = BASE_DIR / "data" / DB_NAME
DB_URI = f"sqlite:///{DB_PATH}"

# Document Paths
DATA_DIR = BASE_DIR / "data"
DOCS_DIR = DATA_DIR / "documents"

# API Keys
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

# Model Configurations
LLM_MODEL = "gpt-4o"  # or "gpt-4-turbo" / "gpt-3.5-turbo"
EMBEDDING_MODEL = "text-embedding-3-small"

# Validation
if not OPENAI_API_KEY:
    raise ValueError("OPENAI_API_KEY not found in .env file. Please check your setup.")

if not DB_PATH.exists():
    raise FileNotFoundError(f"Database not found at {DB_PATH}. Please ensure telecom.db is in the data folder.")