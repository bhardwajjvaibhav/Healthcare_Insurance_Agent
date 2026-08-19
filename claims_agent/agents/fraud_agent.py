"""
Fraud agent — deliberately has NO LLM call.

Fraud signals here are deterministic, auditable rules over structured
data. Delegating "is this duplicate billing" to a language model would
be strictly worse: slower, non-deterministic, harder to audit, and no
more accurate than a direct comparison against claim history. Reserve
LLM calls for tasks that genuinely need language understanding.
"""

from __future__ import annotations
from schemas.claim import ClaimState, FraudCheckResult
from schemas.config import FRAUD_RISK_THRESHOLD
from data.claim_history import CLAIM_HISTORY
from tools.fraud_checks import check_duplicate, check_billing_outlier

# Explicit, named weights — same reasoning as config.py's thresholds:
# if someone asks "why does a duplicate weigh more than an outlier,"
# this is the one place that answers it.
_FLAG_WEIGHTS = {
    "duplicate_claim": 0.6,
    "billing_outlier": 0.35,
}


def run_fraud_check(state: ClaimState) -> ClaimState:
    claim = state.extracted
    if claim is None:
        raise ValueError("fraud_agent requires state.extracted to be set first")

    flags: list[str] = []
    if check_duplicate(claim, CLAIM_HISTORY):
        flags.append("duplicate_claim")
    if check_billing_outlier(claim):
        flags.append("billing_outlier")

    risk_score = min(sum(_FLAG_WEIGHTS.get(f, 0.0) for f in flags), 1.0)
    is_suspicious = risk_score >= FRAUD_RISK_THRESHOLD

    state.fraud_check = FraudCheckResult(
        risk_score=risk_score,
        flags=flags,
        is_suspicious=is_suspicious,
    )
    state.log(
        f"fraud_agent: risk_score={risk_score:.2f} flags={flags} "
        f"is_suspicious={is_suspicious}"
    )
    return state