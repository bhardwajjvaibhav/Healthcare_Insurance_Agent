"""
Decision agent — deliberately has NO LLM call, and this is the one agent
where that choice matters most.

Every input this agent needs already exists as a number or boolean on
ClaimState by the time it runs: extraction confidence, retrieval
confidence, fraud risk, billed amount, eligibility outcome. Turning
"should a human review this" into an LLM prompt would mean asking a
probabilistic model to re-derive a decision a deterministic rule already
makes correctly and auditably. In a domain where "why was this claim
denied" needs a precise, reproducible answer, this has to be code, not a
model's judgment call.

Rules are checked in priority order — the first one that fires wins, and
that order itself is a design decision worth being able to defend:
extraction trust comes first (nothing downstream is trustworthy if the
data itself wasn't extracted with confidence), then fraud (a suspicious
claim shouldn't auto-resolve no matter how clean eligibility looks), then
retrieval confidence, then claim value, and only then the actual coverage
outcome.
"""

from __future__ import annotations
from schemas.claim import ClaimState, ClaimDecision, ClaimStatus
from schemas.config import (
    MIN_EXTRACTION_CONFIDENCE,
    MIN_RETRIEVAL_CONFIDENCE,
    HIGH_VALUE_REVIEW_THRESHOLD,
)


def run_decision(state: ClaimState) -> ClaimState:
    claim = state.extracted
    elig = state.eligibility
    fraud = state.fraud_check
    if claim is None or elig is None or fraud is None:
        raise ValueError(
            "decision_agent requires extraction, eligibility, and fraud_check "
            "to all be set first"
        )

    # Rule 1: don't trust anything downstream if extraction itself was shaky.
    if claim.extraction_confidence < MIN_EXTRACTION_CONFIDENCE:
        decision = ClaimDecision(
            status=ClaimStatus.PENDING_HUMAN_REVIEW,
            decided_by="auto",
            rationale=(
                f"Extraction confidence ({claim.extraction_confidence:.2f}) is "
                f"below the trust threshold ({MIN_EXTRACTION_CONFIDENCE}); the "
                f"underlying claim data itself is not reliable enough to decide on."
            ),
            requires_human_review=True,
        )

    # Rule 2: a suspicious claim never auto-resolves, regardless of how
    # clean eligibility looks — fraud risk overrides coverage correctness.
    elif fraud.is_suspicious:
        decision = ClaimDecision(
            status=ClaimStatus.PENDING_HUMAN_REVIEW,
            decided_by="auto",
            rationale=(
                f"Fraud risk score ({fraud.risk_score:.2f}) crossed the "
                f"suspicious threshold, flags={fraud.flags}. Requires human "
                f"investigation before any coverage decision is made."
            ),
            requires_human_review=True,
        )

    # Rule 3: no confident policy match — refuse to guess coverage.
    elif elig.retrieval_confidence < MIN_RETRIEVAL_CONFIDENCE:
        decision = ClaimDecision(
            status=ClaimStatus.PENDING_HUMAN_REVIEW,
            decided_by="auto",
            rationale=(
                f"No policy document was matched with sufficient confidence "
                f"({elig.retrieval_confidence:.2f}); coverage cannot be "
                f"determined automatically."
            ),
            requires_human_review=True,
        )

    # Rule 4: high-dollar claims always get a second look, even when every
    # other signal is clean — the cost of an auto-approve mistake is higher.
    elif claim.billed_amount > HIGH_VALUE_REVIEW_THRESHOLD:
        decision = ClaimDecision(
            status=ClaimStatus.PENDING_HUMAN_REVIEW,
            decided_by="auto",
            rationale=(
                f"Billed amount (${claim.billed_amount:,.2f}) exceeds the "
                f"high-value review threshold (${HIGH_VALUE_REVIEW_THRESHOLD:,.2f})."
            ),
            requires_human_review=True,
        )

    # Rule 5: clean, confident, policy-documented denial — no ambiguity,
    # no human review needed. The claim IS denied, but the reason is
    # explainable and appealable, which is what makes auto-deny acceptable.
    elif not elig.is_eligible:
        decision = ClaimDecision(
            status=ClaimStatus.AUTO_DENIED,
            decided_by="auto",
            rationale=f"Not eligible: {elig.reasoning}",
            requires_human_review=False,
        )

    # Rule 6: every gate passed — safe to auto-approve.
    else:
        decision = ClaimDecision(
            status=ClaimStatus.AUTO_APPROVED,
            decided_by="auto",
            rationale=f"Eligible and clean on all checks: {elig.reasoning}",
            requires_human_review=False,
        )

    state.decision = decision
    state.status = decision.status
    state.log(
        f"decision_agent: status={decision.status.value} "
        f"requires_human_review={decision.requires_human_review}"
    )
    return state