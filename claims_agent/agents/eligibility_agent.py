"""
Eligibility agent — determines coverage using RAG over policy documents.

Key design choice: is_eligible / requires_preauth / preauth_on_file are
computed in plain Python from the retrieved document and a lookup, NOT
decided by the LLM. The LLM's only job is to write a grounded, readable
reasoning string. Reserve the model for language, not for decisions that
should be deterministic given the facts you already have.

The hallucination guard: if retrieval confidence is below
MIN_RETRIEVAL_CONFIDENCE (or no policy document exists at all for this
procedure code), the agent explicitly refuses to determine coverage
rather than letting the model guess. That's the entire point of doing
RAG instead of asking the model "is this covered?" directly.
"""

from __future__ import annotations
from schemas.claim import ClaimState, EligibilityResult
from schemas.config import MIN_RETRIEVAL_CONFIDENCE
from tools.llm_client import LLMClient
from tools.policy_store import PolicyStore

SYSTEM_PROMPT = """You write a short, factual eligibility reasoning statement
for a healthcare claim. You must base your statement ONLY on the policy text
provided to you. Do not use outside knowledge of insurance policies in
general. If the provided text doesn't fully answer the question, say so
explicitly rather than filling the gap with a plausible-sounding guess."""

# Mock "member eligibility system" lookup — in production this would be a
# real API call to a payer/eligibility system. CLM-003 deliberately has no
# preauth on file, matching the synthetic claim's note.
_MOCK_PREAUTH_ON_FILE = {
    "CLM-003": False,
}


def _check_preauth_on_file(claim_id: str) -> bool:
    return _MOCK_PREAUTH_ON_FILE.get(claim_id, True)


def _mock_reasoning_for(document_id: str, policy_text: str) -> dict:
    """Deterministic mock reasoning, grounded in the actual retrieved
    policy text — same grounding constraint a real LLM call would follow."""
    return {"reasoning": f"Per policy: {policy_text.strip()}"}


def run_eligibility(state: ClaimState, llm: LLMClient, policy_store: PolicyStore) -> ClaimState:
    claim = state.extracted
    if claim is None:
        raise ValueError("eligibility_agent requires state.extracted to be set first")

    # NOTE: real claims can have multiple procedure codes. We check the
    # first one here for clarity — a production version would loop over
    # all codes and aggregate results. Flagging this rather than hiding it.
    procedure_code = claim.procedure_codes[0]
    query_text = " ".join(claim.diagnosis_codes)

    doc, score = policy_store.retrieve(procedure_code, query_text=query_text)

    if doc is None or score < MIN_RETRIEVAL_CONFIDENCE:
        state.eligibility = EligibilityResult(
            is_eligible=False,
            plan_name="unknown",
            covered_procedures=[],
            requires_preauth=False,
            preauth_on_file=False,
            reasoning=(
                f"No policy document matched procedure {procedure_code} with "
                f"sufficient confidence (score={score:.2f}, threshold="
                f"{MIN_RETRIEVAL_CONFIDENCE}). Coverage cannot be determined "
                f"automatically."
            ),
            retrieval_confidence=score,
        )
        state.log(
            f"eligibility_agent: NO CONFIDENT POLICY MATCH for {procedure_code} "
            f"(score={score:.2f}) -> requires human review"
        )
        return state

    preauth_on_file = _check_preauth_on_file(claim.claim_id)
    is_eligible = (not doc.requires_preauth) or preauth_on_file

    reasoning_response = llm.structured_call(
        system_prompt=SYSTEM_PROMPT,
        user_prompt=f"Policy text:\n{doc.text}\n\nWrite a one-sentence eligibility reasoning statement.",
        mock_response=_mock_reasoning_for(claim.claim_id, doc.text),
    )

    state.eligibility = EligibilityResult(
        is_eligible=is_eligible,
        plan_name=doc.plan_name,
        covered_procedures=[procedure_code],
        requires_preauth=doc.requires_preauth,
        preauth_on_file=preauth_on_file,
        reasoning=reasoning_response["reasoning"],
        retrieval_confidence=score,
    )
    state.log(
        f"eligibility_agent: {procedure_code} -> is_eligible={is_eligible} "
        f"(preauth_required={doc.requires_preauth}, on_file={preauth_on_file}, "
        f"retrieval_score={score:.2f})"
    )
    return state