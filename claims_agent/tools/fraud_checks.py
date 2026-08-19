"""
Fraud detection logic — pure rules over structured data, no LLM.

Two checks:
  1. duplicate billing — same member+provider+procedure within a
     short window of an already-submitted claim
  2. billing outlier — amount well above the expected baseline for
     that procedure code

Both are the kind of decision you want fully deterministic and
auditable — "why was this flagged" should always have a precise,
reproducible answer, never "the model thought so."
"""

from __future__ import annotations
from schemas.claim import ExtractedClaim
from schemas.claim_history import ClaimHistoryEntry

DUPLICATE_WINDOW_DAYS = 14

# Reference baseline billed amount per procedure code. In production this
# would come from real claims analytics (e.g. a rolling median), not a
# hardcoded dict — but the interface (compare against an expected
# baseline) stays the same regardless of where the baseline comes from.
_REFERENCE_AVG_BILLED = {
    "99213": 150.0,
    "83036": 80.0,
    "72148": 2200.0,
    "29881": 7500.0,
}
_OUTLIER_MULTIPLIER = 1.5


def check_duplicate(claim: ExtractedClaim, history: list[ClaimHistoryEntry]) -> bool:
    for entry in history:
        if (
            entry.member_id == claim.member_id
            and entry.provider_npi == claim.provider_npi
            and entry.procedure_code in claim.procedure_codes
        ):
            gap_days = abs((claim.date_of_service - entry.date_of_service).days)
            if gap_days <= DUPLICATE_WINDOW_DAYS:
                return True
    return False


def check_billing_outlier(claim: ExtractedClaim) -> bool:
    for code in claim.procedure_codes:
        baseline = _REFERENCE_AVG_BILLED.get(code)
        if baseline and claim.billed_amount > baseline * _OUTLIER_MULTIPLIER:
            return True
    return False