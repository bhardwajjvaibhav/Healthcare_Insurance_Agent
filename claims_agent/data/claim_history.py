"""
Synthetic claim history — claims already submitted/adjudicated before the
current batch arrives.

The second entry deliberately collides with CLM-004 (same member,
provider, and procedure code, 3 days apart) to exercise the
duplicate-billing flag in fraud_checks.py.
"""

from datetime import date
from schemas.claim_history import ClaimHistoryEntry

CLAIM_HISTORY: list[ClaimHistoryEntry] = [
    ClaimHistoryEntry(
        member_id="MB-88213", provider_npi="1234567890",
        procedure_code="99213", date_of_service=date(2026, 6, 2),
    ),
    ClaimHistoryEntry(
        member_id="MB-31207", provider_npi="1234567890",
        procedure_code="29881", date_of_service=date(2026, 7, 11),
    ),
]