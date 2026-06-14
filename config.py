import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).parent
STORAGE_DIR = BASE_DIR / "storage"
DOCUMENTS_DIR = STORAGE_DIR / "documents"
DB_PATH = STORAGE_DIR / "opspilot.db"

# Fail fast — never silently use None
OPENAI_API_KEY: str = os.environ["OPENAI_API_KEY"]

EMBEDDING_MODEL = "text-embedding-3-small"
EMBEDDING_DIMS = 1536
CHAT_MODEL = "openai-chat:gpt-4o"

CHUNK_TARGET_TOKENS = 512
CHUNK_MAX_TOKENS = 800
CHUNK_OVERLAP_TOKENS = 75
TOP_K_RETRIEVAL = 5

# Ensure storage directories exist on import
DOCUMENTS_DIR.mkdir(parents=True, exist_ok=True)
