from __future__ import annotations
from schemas.claim import ClaimState, ExtractedClaim
from schemas.config import MIN_EXTRACTION_CONFIDENCE
from tools.llm_client import LLMClient


SYSTEM_PROMPT = """You are a healthcare claims extraction specialist.
Extract structured fields from raw claim text (which may be messy OCR output).
If a field is ambiguous or unreadable, make your best guess but reflect that
uncertainty honestly in extraction_confidence (0.0-1.0). Never fabricate a
value with high confidence — a wrong guess stated confidently is worse than
an honest low-confidence flag, because it will bypass human review downstream."""


def _mock_response_for(document_id: str) -> dict:
    """
    Deterministic mock outputs for our synthetic eval set, so the graph is
    fully testable offline. In production these would come from the LLM;
    here they encode the SAME judgment calls we'd want the model to make.
    """
    mocks = {
        "CLM-001": dict(
            claim_id="CLM-001", patient_name="Priya Sharma", patient_dob="1990-04-12",
            member_id="MB-88213", provider_npi="1234567890",
            diagnosis_codes=["J06.9"], procedure_codes=["99213"],
            date_of_service="2026-07-10", billed_amount=145.00,
            extraction_confidence=0.98,
        ),
        "CLM-002": dict(
            claim_id="CLM-002", patient_name="Rahul Verma", patient_dob="1985-11-02",
            member_id="MB-77412", provider_npi="9876543210",
            diagnosis_codes=["E11.9"], procedure_codes=["83036"],
            date_of_service="2026-07-05", billed_amount=890.00,
            extraction_confidence=0.42,  # degraded OCR -> low confidence, on purpose
        ),
        "CLM-003": dict(
            claim_id="CLM-003", patient_name="Ananya Iyer", patient_dob="1978-02-20",
            member_id="MB-55019", provider_npi="1122334455",
            diagnosis_codes=["M54.5"], procedure_codes=["72148"],
            date_of_service="2026-07-12", billed_amount=2400.00,
            extraction_confidence=0.95,
        ),
        "CLM-004": dict(
            claim_id="CLM-004", patient_name="Vikram Nair", patient_dob="1995-09-30",
            member_id="MB-31207", provider_npi="1234567890",
            diagnosis_codes=["M25.561"], procedure_codes=["29881"],
            date_of_service="2026-07-14", billed_amount=8900.00,
            extraction_confidence=0.93,
        ),
    }
    return mocks[document_id]



def run_extraction(state:Claimstate,llm:LLMClient) -> ClaimState:
    doc=state.raw_document
    raw=llm.structured_call(
        system_prompt=SYSTEM_PROMPT,
        user_prompt=f"Extract st5ructure fields form this claim document:\n\n{doc.raw_text}",
        mock_response=_mock_response_for(doc.document_id),
    )

    try:
        state.extracted = ExtractedClaim(**raw)
    except Exception as e:
        # A validation failure here is a HARD stop, not a soft warning —
        # every downstream agent assumes state.extracted is trustworthy.
        state.log(f"EXTRACTION_FAILED: {e}")
        raise
    if state.extracted.extraction_confidence < MIN_EXTRACTION_CONFIDENCE:
        state.log(
            f"extraction_agent: LOW CONFIDENCE ({state.extracted.extraction_confidence}) "
            f"for {state.extracted.claim_id} -> will require human review downstream"
        )
    else:
        state.log(
            f"extraction_agent: parsed {state.extracted.claim_id} "
            f"(confidence={state.extracted.extraction_confidence})"
        )
    return state