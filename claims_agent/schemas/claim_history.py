"""Schema for a single historical claim record, used by fraud checks to
detect duplicate billing. Kept separate from claim.py: this represents
already-adjudicated claims, not a claim currently moving through the
pipeline."""

from __future__ import annotations
from datetime import date
from pydantic import BaseModel


class ClaimHistoryEntry(BaseModel):
    member_id: str
    provider_npi: str
    procedure_code: str
    date_of_service: date