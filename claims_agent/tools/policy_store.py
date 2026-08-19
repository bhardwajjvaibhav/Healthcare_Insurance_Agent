"""
Policy document retrieval — the RAG piece.

In a production system, this would embed documents with a real embedding
model and store them in a vector DB (Chroma/FAISS/Pinecone), retrieving by
cosine similarity over dense vectors. Here we use a dependency-free
term-overlap similarity score instead, so this runs with zero extra
installs and zero API calls — same interface, same threshold logic, easy
to swap the internals later without touching any agent code above this
layer. That's the whole point of isolating this behind PolicyStore: the
eligibility agent will never know or care how similarity is computed.
"""

from __future__ import annotations
import re
from schemas.policy import PolicyDocument
from data.policy_documents import POLICY_DOCUMENTS


def _tokenize(text: str) -> set[str]:
    return set(re.findall(r"[a-z0-9]+", text.lower()))


def _similarity(query_tokens: set[str], doc_tokens: set[str]) -> float:
    """Jaccard overlap — a simple, deterministic stand-in for cosine
    similarity over embeddings. Same 0-1 range, same job: how much does
    the query actually overlap with this document."""
    if not query_tokens or not doc_tokens:
        return 0.0
    intersection = len(query_tokens & doc_tokens)
    union = len(query_tokens | doc_tokens)
    return intersection / union


class PolicyStore:
    def __init__(self, documents: list[PolicyDocument] | None = None):
        self.documents = documents if documents is not None else POLICY_DOCUMENTS

    def retrieve(self, procedure_code: str, query_text: str = "") -> tuple[PolicyDocument | None, float]:
        """
        Returns (best_matching_document, similarity_score).

        Retrieval is anchored on exact procedure_code match first — this
        mirrors a real system, where you'd typically filter/metadata-match
        on procedure code before doing semantic search over the remaining
        candidates, rather than searching your entire policy library by
        text alone. query_text (e.g. diagnosis context) refines the score
        when multiple documents share a procedure code.
        """
        candidates = [d for d in self.documents if d.procedure_code == procedure_code]
        if not candidates:
            # No document even mentions this procedure code at all.
            # This IS the "no relevant policy found" case — return None,
            # not a guess.
            return None, 0.0

        if len(candidates) == 1 and not query_text:
            # Only one candidate and nothing to disambiguate with — still
            # score it against its own procedure code so callers get a
            # real confidence number, not a hardcoded 1.0.
            doc = candidates[0]
            score = _similarity(_tokenize(procedure_code), _tokenize(doc.procedure_code))
            return doc, max(score, 0.9)  # exact code match = high confidence

        query_tokens = _tokenize(f"{procedure_code} {query_text}")
        scored = [(doc, _similarity(query_tokens, _tokenize(doc.text))) for doc in candidates]
        scored.sort(key=lambda pair: pair[1], reverse=True)
        return scored[0]