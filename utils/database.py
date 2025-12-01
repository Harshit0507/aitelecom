import sqlite3
import pandas as pd
from sqlalchemy import create_engine, inspect, text
from langchain_community.utilities import SQLDatabase
from config.config import DB_URI, DB_PATH

class TelecomDatabase:
    """
    Centralized database handler for the Telecom Assistant.
    Provides methods for raw connections, SQLAlchemy engines, and LangChain tools.
    """
    
    def __init__(self):
        self.db_path = DB_PATH
        self.db_uri = DB_URI
        self.engine = create_engine(self.db_uri)
        self._test_connection()

    def _test_connection(self):
        """Verifies database connectivity on initialization."""
        try:
            with self.engine.connect() as conn:
                conn.execute(text("SELECT 1"))
            print(f"✅ Database connected successfully: {self.db_path.name}")
        except Exception as e:
            print(f"❌ Database connection failed: {e}")
            raise

    def get_engine(self):
        """Returns the SQLAlchemy engine."""
        return self.engine

    def get_langchain_database(self):
        """
        Returns a LangChain SQLDatabase wrapper.
        Essential for LangChain and CrewAI agents to understand the schema automatically.
        """
        return SQLDatabase(self.engine)

    def get_table_info(self):
        """Returns a summary of all tables in the database."""
        inspector = inspect(self.engine)
        tables = inspector.get_table_names()
        info = {}
        for table in tables:
            columns = [col['name'] for col in inspector.get_columns(table)]
            info[table] = columns
        return info

    def run_query(self, query: str) -> pd.DataFrame:
        """Executes a read-only query and returns a Pandas DataFrame."""
        try:
            return pd.read_sql(query, self.engine)
        except Exception as e:
            return pd.DataFrame({"error": [str(e)]})

# Singleton instance for easy import
db = TelecomDatabase()