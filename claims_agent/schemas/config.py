"""
Centralized thresholds and constants for the claims pipeline.

Why this file exists: every agent below needs at least one "cutoff" to
decide when it's NOT confident enough to proceed automatically. If each
agent hardcodes its own number, those numbers quietly drift out of sync
as the system evolves, and nobody can answer "why 0.7 and not 0.6" because
it's scattered across five files. One file, one place to tune, one place
to justify in a design review.
"""

# Below this, the extraction agent's output is not trusted enough to
# proceed automatically -> route the claim to human review instead of
# letting a shaky extraction silently flow downstream.
MIN_EXTRACTION_CONFIDENCE = 0.70

# Below this, the RAG retrieval step didn't find a clearly relevant policy
# passage -> the eligibility agent must say "no policy found", never guess
# coverage from the model's general knowledge.
MIN_RETRIEVAL_CONFIDENCE = 0.65

# Above this risk score, the fraud agent marks a claim suspicious enough
# to force human review regardless of what the eligibility check said.
FRAUD_RISK_THRESHOLD = 0.60

# Claims billed above this amount always get a human review gate, even if
# every other signal looks clean — high-dollar claims get an extra check
# purely because the cost of an auto-approve mistake is higher.
HIGH_VALUE_REVIEW_THRESHOLD = 5000.00

# Safety cap on any future revise/critique loop in this pipeline (e.g. if
# a human-review queue itself gets an agent-assisted second look later).
# Prevents an agent looping on itself indefinitely and burning tokens.
MAX_REVISION_LOOPS = 2