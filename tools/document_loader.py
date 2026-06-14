import shutil
import uuid
from pathlib import Path

from config import DOCUMENTS_DIR

SUPPORTED_EXTENSIONS = {".md", ".txt"}


def load_document(file_path: str) -> dict:
    """Validate, copy to storage, and return metadata + raw content.

    Returns:
        {
            "doc_id": str (UUID),
            "filename": str (original filename),
            "stored_path": Path (location in storage/documents/),
            "content": str (raw file text),
        }
    """
    path = Path(file_path).resolve()
    if not path.exists():
        raise FileNotFoundError(f"File not found: {path}")
    if path.suffix.lower() not in SUPPORTED_EXTENSIONS:
        raise ValueError(
            f"Unsupported file type '{path.suffix}'. Supported: {', '.join(SUPPORTED_EXTENSIONS)}"
        )

    doc_id = str(uuid.uuid4())
    dest = DOCUMENTS_DIR / f"{doc_id}{path.suffix}"
    shutil.copy2(path, dest)
    content = path.read_text(encoding="utf-8")

    return {
        "doc_id": doc_id,
        "filename": path.name,
        "stored_path": dest,
        "content": content,
    }
