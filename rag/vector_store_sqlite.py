import sqlite3
import struct
from pathlib import Path

import sqlite_vec


def _serialize(vector: list[float]) -> bytes:
    return struct.pack(f"{len(vector)}f", *vector)


def get_connection(db_path: str) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.enable_load_extension(True)
    sqlite_vec.load(conn)
    conn.enable_load_extension(False)
    init_db(conn)
    return conn


def init_db(conn: sqlite3.Connection) -> None:
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS documents (
            doc_id      TEXT PRIMARY KEY,
            filename    TEXT NOT NULL,
            file_path   TEXT NOT NULL,
            created_at  TEXT NOT NULL DEFAULT (datetime('now')),
            chunk_count INTEGER NOT NULL DEFAULT 0
        );

        CREATE TABLE IF NOT EXISTS chunks (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            chunk_id    TEXT UNIQUE NOT NULL,
            doc_id      TEXT NOT NULL REFERENCES documents(doc_id),
            chunk_index INTEGER NOT NULL,
            content     TEXT NOT NULL,
            token_count INTEGER NOT NULL
        );

        CREATE VIRTUAL TABLE IF NOT EXISTS vec_chunks
            USING vec0(embedding float[1536]);
    """)
    conn.commit()


def add_document(
    conn: sqlite3.Connection,
    doc_id: str,
    filename: str,
    file_path: str,
    chunks_with_embeddings: list[tuple[str, int, list[float]]],
) -> None:
    """Insert a document and all its chunks in a single transaction.

    chunks_with_embeddings: list of (content, token_count, embedding)
    """
    with conn:
        conn.execute(
            "INSERT INTO documents(doc_id, filename, file_path, chunk_count) VALUES (?, ?, ?, ?)",
            [doc_id, filename, file_path, len(chunks_with_embeddings)],
        )
        for idx, (content, token_count, embedding) in enumerate(chunks_with_embeddings):
            chunk_id = f"{doc_id}#{idx}"
            cur = conn.execute(
                "INSERT INTO chunks(chunk_id, doc_id, chunk_index, content, token_count) "
                "VALUES (?, ?, ?, ?, ?)",
                [chunk_id, doc_id, idx, content, token_count],
            )
            conn.execute(
                "INSERT INTO vec_chunks(rowid, embedding) VALUES (?, ?)",
                [cur.lastrowid, _serialize(embedding)],
            )


def search_chunks(
    conn: sqlite3.Connection,
    query_embedding: list[float],
    top_k: int = 5,
) -> list[dict]:
    rows = conn.execute(
        """
        SELECT
            c.chunk_id,
            c.doc_id,
            c.content,
            c.token_count,
            v.distance
        FROM vec_chunks v
        JOIN chunks c ON c.id = v.rowid
        WHERE v.embedding MATCH ?
          AND k = ?
        ORDER BY v.distance
        """,
        [_serialize(query_embedding), top_k],
    ).fetchall()
    return [dict(r) for r in rows]


def list_all_documents(conn: sqlite3.Connection) -> list[dict]:
    rows = conn.execute(
        "SELECT doc_id, filename, chunk_count, created_at FROM documents ORDER BY created_at DESC"
    ).fetchall()
    return [dict(r) for r in rows]


def rebuild_embeddings(
    conn: sqlite3.Connection,
    embeddings: list[tuple[int, list[float]]],
) -> None:
    """Replace all vec_chunks rows. embeddings: list of (chunk integer id, embedding)."""
    with conn:
        conn.execute("DELETE FROM vec_chunks")
        for row_id, embedding in embeddings:
            conn.execute(
                "INSERT INTO vec_chunks(rowid, embedding) VALUES (?, ?)",
                [row_id, _serialize(embedding)],
            )
