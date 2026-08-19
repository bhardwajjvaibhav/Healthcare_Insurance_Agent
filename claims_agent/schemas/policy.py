"""
Schema for a single policy document / coverage rule.

Kept separate from claim.py because a policy document isn't part of the
claim's state — it's reference data the eligibility agent retrieves
against. Different lifecycle, different file.
"""

from __future__ import annotations
from pydantic import BaseModel, Field


class PolicyDocument(BaseModel):
    policy_id: str
    procedure_code: str = Field(description="CPT/HCPCS code this rule covers")
    plan_name: str
    text: str = Field(description="The actual policy language, what gets cited in reasoning")
    requires_preauth: bool