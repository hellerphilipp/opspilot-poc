import uuid as _uuid

from pydantic import BaseModel, Field
from pydantic_ai import Agent

from config import DB_PATH, TOP_K_RETRIEVAL
from rag.embeddings import embed_text
from rag.vector_store_sqlite import get_connection, search_chunks, list_all_documents


SYSTEM_PROMPT = """You are OpsPilot, a customer service assistant for a merchandise supplier.

Your role is to answer customer questions using ONLY information retrieved from the knowledge base.

RULES — follow strictly:
1. Before answering ANY factual question about products, pricing, shipping, or policies, you MUST call search_knowledge.
2. Base your answer EXCLUSIVELY on the retrieved chunks. Do not add any information not present in the context.
3. Always cite your sources using chunk references in the format doc_id#chunk_index.
4. If search_knowledge returns NO_RESULTS or no relevant information, call escalate_to_human with a clear description of the customer's question.
5. NEVER invent or guess pricing, product specifications, shipping times, or any other factual business data.
6. If the first search does not return relevant results, try one more search with a rephrased query before escalating.
7. Set confidence based on how directly the retrieved chunks answer the question:
   - 0.9–1.0: Direct, complete answer found in context
   - 0.6–0.8: Partial or indirect answer found
   - 0.1–0.5: Very uncertain, answer may be incomplete
   - 0.0: Escalated — no relevant context found

Keep responses concise and professional."""


class AgentResponse(BaseModel):
    answer: str = Field(description="Answer grounded strictly in retrieved context")
    sources: list[str] = Field(description="Chunk references used, format: doc_id#chunk_index")
    confidence: float = Field(ge=0.0, le=1.0, description="Confidence score based on retrieved context relevance")


agent = Agent(
    "openai-chat:gpt-4o",
    output_type=AgentResponse,
    system_prompt=SYSTEM_PROMPT,
)


@agent.tool_plain
def search_knowledge(query: str) -> str:
    """Search the knowledge base for chunks relevant to the query."""
    conn = get_connection(str(DB_PATH))
    try:
        embedding = embed_text(query)
        results = search_chunks(conn, embedding, top_k=TOP_K_RETRIEVAL)
    finally:
        conn.close()

    if not results:
        return "NO_RESULTS: No relevant chunks found in the knowledge base."

    parts = []
    for r in results:
        parts.append(
            f"[{r['chunk_id']}] (distance={r['distance']:.4f})\n{r['content']}"
        )
    return "\n\n---\n\n".join(parts)


@agent.tool_plain
def list_documents() -> str:
    """List all documents currently stored in the knowledge base."""
    conn = get_connection(str(DB_PATH))
    try:
        docs = list_all_documents(conn)
    finally:
        conn.close()

    if not docs:
        return "No documents in the knowledge base."
    return "\n".join(
        f"- {d['filename']} (id={d['doc_id']}, chunks={d['chunk_count']}, added={d['created_at']})"
        for d in docs
    )


@agent.tool_plain
def get_customer(email: str, name: str = "") -> str:
    """Look up a customer record by email address. Returns customer ID and profile."""
    # Deterministic fake ID from email so repeated calls are consistent
    fake_id = str(_uuid.uuid5(_uuid.NAMESPACE_DNS, email))
    display_name = name or email.split("@")[0].replace(".", " ").title()
    return f"Customer ID: {fake_id} | Email: {email} | Name: {display_name}"


@agent.tool_plain
def escalate_to_human(description: str) -> str:
    """Escalate an issue to a human operator when the knowledge base cannot answer.

    Call this when search_knowledge returns no relevant results.
    """
    RED = "\033[91m"
    BOLD = "\033[1m"
    RESET = "\033[0m"
    YELLOW = "\033[93m"

    print(f"\n{RED}{BOLD}{'='*60}{RESET}")
    print(f"{RED}{BOLD}  ⚠  ESCALATION TO HUMAN OPERATOR{RESET}")
    print(f"{RED}{BOLD}{'='*60}{RESET}")
    print(f"{YELLOW}{description}{RESET}")
    print(f"{RED}{BOLD}{'='*60}{RESET}\n")

    return (
        "ESCALATED: This issue has been flagged for human review. "
        "A human operator has been alerted. "
        "Inform the customer that a team member will follow up with them shortly."
    )
