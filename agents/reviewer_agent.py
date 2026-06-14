from pydantic import BaseModel


class ReviewResult(BaseModel):
    approved: bool
    reason: str


def review_response(query: str, history: list, response: str) -> ReviewResult:
    """Stub reviewer — always approves. Wire to an actual LLM judge later."""
    return ReviewResult(approved=True, reason="Auto-approved by stub reviewer.")
