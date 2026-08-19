from schemas.claim import ClaimState
from data.synthetic_claims import SYNTHETIC_CLAIMS
from tools.llm_client import LLMClient
from tools.policy_store import PolicyStore
from agents.extraction_agent import run_extraction
from agents.eligibility_agent import run_eligibility

llm = LLMClient(mock_mode=True)
store = PolicyStore()

for doc in SYNTHETIC_CLAIMS:
    state = ClaimState(raw_document=doc)
    state = run_extraction(state, llm)
    state = run_eligibility(state, llm, store)
    e = state.eligibility
    print(doc.document_id, "-> is_eligible:", e.is_eligible, "retrieval_confidence:", e.retrieval_confidence, "plan:", e.plan_name)