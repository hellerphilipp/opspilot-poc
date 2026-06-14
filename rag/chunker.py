import re

import tiktoken

_ENCODING = tiktoken.get_encoding("cl100k_base")


def count_tokens(text: str) -> int:
    return len(_ENCODING.encode(text))


def _build_overlap(parts: list[str], overlap_tokens: int) -> list[str]:
    """Return the last N-tokens-worth of parts in forward order."""
    result = []
    total = 0
    for part in reversed(parts):
        t = count_tokens(part)
        if total + t > overlap_tokens:
            break
        result.append(part)
        total += t
    return list(reversed(result))


def chunk_document(
    text: str,
    target_tokens: int = 512,
    max_tokens: int = 800,
    overlap_tokens: int = 75,
) -> list[dict]:
    """Split text into overlapping chunks, preserving markdown headings.

    Returns list of {"content": str, "token_count": int}.
    """
    paragraphs = re.split(r"\n{2,}", text.strip())
    chunks: list[dict] = []
    current_parts: list[str] = []
    current_tokens = 0

    for para in paragraphs:
        para = para.strip()
        if not para:
            continue

        is_heading = para.startswith("#")
        para_tokens = count_tokens(para)

        # Flush current chunk when we hit a heading or exceed target size
        if current_tokens > 0 and (is_heading or current_tokens + para_tokens > target_tokens):
            chunks.append({
                "content": "\n\n".join(current_parts),
                "token_count": current_tokens,
            })
            overlap = _build_overlap(current_parts, overlap_tokens)
            current_parts = overlap
            current_tokens = sum(count_tokens(p) for p in current_parts)

        current_parts.append(para)
        current_tokens += para_tokens

        # Emergency flush for a single oversized paragraph
        if current_tokens > max_tokens:
            chunks.append({
                "content": "\n\n".join(current_parts),
                "token_count": current_tokens,
            })
            current_parts = []
            current_tokens = 0

    if current_parts:
        chunks.append({
            "content": "\n\n".join(current_parts),
            "token_count": current_tokens,
        })

    return chunks
