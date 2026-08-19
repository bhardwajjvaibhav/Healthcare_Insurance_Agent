from __future__ import annotations
from datetime import date
from enum import Enum
from typing import Optional
from pydantic import BaseModel,Field,field_validator

class RawClaimDocument(BaseModel):
    document_id:str
    raw_text:str
    source:str = Field (description="e.g. 'fax_ocr,'web_portal")


class ExtractedClaim(BaseModel):
    claim_id:str
    patient_name:str
    patient_dob:date
    member_id:str
    provider_npi:str=Field(description="National Provider Identifier")
    diagnosis_codes: list[str] = Field (description="icd-10 codes")
    procedure_codes: list[str]=Field (description="CPT/HCPCS Codes")
    date_of_service:date
    billed_amount:float=Field(gt=0)
    extraction_confidence:float=Field(
        ge=0 , le=1,
        description="How confident the extraction agent is in this structured "
                    "data. Low confidence should route to human review, not "
                    "silently proceed — this is our first hallucination guard."
    )

    @field_validator("diagnosis_codes", "procedure_codes")
    @classmethod
    def non_empty(cls, v: list[str]) -> list[str]:
        if not v:
            raise ValueError("must contain at least one code")
        return v
class ClaimStatus(str, Enum):
    INTAKE = "intake"
    EXTRACTED = "extracted"
    ELIGIBILITY_CHECKED = "eligibility_checked"
    FRAUD_CHECKED = "fraud_checked"
    AUTO_APPROVED = "auto_approved"
    AUTO_DENIED = "auto_denied"
    PENDING_HUMAN_REVIEW = "pending_human_review"
    HUMAN_APPROVED = "human_approved"
    HUMAN_DENIED = "human_denied"
    NOTIFIED = "notified"

class EligibilityResult(BaseModel):
    is_eligible: bool
    plan_name: str
    covered_procedures: list[str]
    requires_preauth: bool
    preauth_on_file: bool
    reasoning: str = Field(description="Cited from policy doc retrieval, not free text")
    retrieval_confidence: float = Field(
        ge=0, le=1,
        description="Similarity score from the RAG retrieval step. Below "
                    "threshold means 'no relevant policy found' -> must not "
                    "guess, must route to human review."
    )
class FraudCheckResult(BaseModel):
    risk_score: float = Field(ge=0, le=1)
    flags: list[str] = Field(default_factory=list, description="e.g. 'duplicate_claim', 'billing_outlier'")
    is_suspicious: bool


class ClaimDecision(BaseModel):
    status: ClaimStatus
    decided_by: str = Field(description="'auto' or a human reviewer id")
    rationale: str
    requires_human_review: bool


class ClaimState(BaseModel):
    """
    The single object passed through every node of the LangGraph.
    This IS the 'state' concept — explicit, inspectable, checkpointable
    at every step. Nothing lives only in an LLM's head.
    """
    raw_document: RawClaimDocument
    extracted: Optional[ExtractedClaim] = None
    eligibility: Optional[EligibilityResult] = None
    fraud_check: Optional[FraudCheckResult] = None
    decision: Optional[ClaimDecision] = None
    notification_draft: Optional[str] = None
    status: ClaimStatus = ClaimStatus.INTAKE
    trace: list[str] = Field(default_factory=list, description="Audit log — one entry per node")

    def log(self, entry: str) -> None:
        self.trace.append(entry)