#!/usr/bin/env python3
import argparse
import sys

from config import DB_PATH, CHUNK_TARGET_TOKENS, CHUNK_MAX_TOKENS, CHUNK_OVERLAP_TOKENS


def cmd_chat() -> None:
    from agents.primary_agent import agent

    print("OpsPilot Chat — type 'exit' to quit")
    print("-" * 40)

    message_history = []

    while True:
        try:
            user_input = input("\nYou: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nGoodbye.")
            break

        if not user_input:
            continue
        if user_input.lower() in ("exit", "quit", "q"):
            print("Goodbye.")
            break

        try:
            result = agent.run_sync(user_input, message_history=message_history)
            message_history = result.all_messages()

            response = result.output
            print(f"\nAssistant: {response.answer}")
            if response.sources:
                print(f"\nSources: {', '.join(response.sources)}")
            print(f"Confidence: {response.confidence:.0%}")
        except Exception as e:
            print(f"\nError: {e}", file=sys.stderr)


def cmd_add_document(file_path: str) -> None:
    from tools.document_loader import load_document
    from rag.chunker import chunk_document
    from rag.embeddings import embed_batch
    from rag.vector_store_sqlite import get_connection, add_document

    print(f"Loading {file_path}...")
    doc = load_document(file_path)

    print("Chunking...")
    chunks = chunk_document(
        doc["content"],
        target_tokens=CHUNK_TARGET_TOKENS,
        max_tokens=CHUNK_MAX_TOKENS,
        overlap_tokens=CHUNK_OVERLAP_TOKENS,
    )
    print(f"  {len(chunks)} chunks created")

    print("Embedding...")
    texts = [c["content"] for c in chunks]
    embeddings = embed_batch(texts)

    chunks_with_embeddings = [
        (c["content"], c["token_count"], emb)
        for c, emb in zip(chunks, embeddings)
    ]

    conn = get_connection(str(DB_PATH))
    add_document(conn, doc["doc_id"], doc["filename"], str(doc["stored_path"]), chunks_with_embeddings)
    conn.close()

    print(f"\nDone.")
    print(f"  doc_id : {doc['doc_id']}")
    print(f"  file   : {doc['filename']}")
    print(f"  chunks : {len(chunks)}")


def cmd_rebuild_index() -> None:
    from rag.embeddings import embed_batch
    from rag.vector_store_sqlite import get_connection, rebuild_embeddings

    conn = get_connection(str(DB_PATH))

    rows = conn.execute("SELECT id, content FROM chunks ORDER BY id").fetchall()
    if not rows:
        print("No chunks found — nothing to rebuild.")
        conn.close()
        return

    print(f"Re-embedding {len(rows)} chunks...")
    texts = [r["content"] for r in rows]
    embeddings = embed_batch(texts)

    pairs = [(r["id"], emb) for r, emb in zip(rows, embeddings)]
    rebuild_embeddings(conn, pairs)
    conn.close()

    print(f"Rebuilt index for {len(rows)} chunks.")


def cmd_inspect(doc_id: str) -> None:
    from rag.vector_store_sqlite import get_connection

    conn = get_connection(str(DB_PATH))

    doc = conn.execute(
        "SELECT * FROM documents WHERE doc_id = ?", [doc_id]
    ).fetchone()

    if not doc:
        print(f"Document not found: {doc_id}", file=sys.stderr)
        conn.close()
        sys.exit(1)

    print(f"\n{doc['filename']}  ({doc['chunk_count']} chunks)")
    print(f"doc_id   : {doc['doc_id']}")
    print(f"added    : {doc['created_at']}")
    print(f"stored   : {doc['file_path']}")
    print()

    chunks = conn.execute(
        "SELECT chunk_id, chunk_index, token_count, content "
        "FROM chunks WHERE doc_id = ? ORDER BY chunk_index",
        [doc_id],
    ).fetchall()
    conn.close()

    for chunk in chunks:
        preview = chunk["content"][:300].replace("\n", " ")
        if len(chunk["content"]) > 300:
            preview += "..."
        print(f"[{chunk['chunk_id']}] ({chunk['token_count']} tokens)")
        print(f"  {preview}")
        print()


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="app",
        description="OpsPilot — document-grounded AI assistant",
    )
    subparsers = parser.add_subparsers(dest="command", metavar="COMMAND")

    subparsers.add_parser("chat", help="Start an interactive chat session")

    add_doc = subparsers.add_parser("add-document", help="Ingest a .md or .txt file")
    add_doc.add_argument("file", help="Path to the file to ingest")

    subparsers.add_parser("rebuild-index", help="Re-embed all stored chunks")

    inspect_p = subparsers.add_parser("inspect", help="Show chunks for a document")
    inspect_p.add_argument("doc_id", help="Document ID (from add-document output)")

    args = parser.parse_args()

    if args.command is None:
        parser.print_help()
        sys.exit(1)

    if args.command == "chat":
        cmd_chat()
    elif args.command == "add-document":
        cmd_add_document(args.file)
    elif args.command == "rebuild-index":
        cmd_rebuild_index()
    elif args.command == "inspect":
        cmd_inspect(args.doc_id)


if __name__ == "__main__":
    main()
