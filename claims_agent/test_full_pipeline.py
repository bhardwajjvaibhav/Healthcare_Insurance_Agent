from schemas.claim import ClaimState
from data.synthetic_claims import SYNTHETIC_CLAIMS
from tools.llm_client import LLMClient
from tools.policy_store import PolicyStore
from agents.extraction_agent import run_extraction
from agents.eligibility_agent import run_eligibility
from agents.fraud_agent import run_fraud_check
from agents.decision_agent import run_decision

llm = LLMClient(mock_mode=True)
store = PolicyStore()

for doc in SYNTHETIC_CLAIMS:
    state = ClaimState(raw_document=doc)
    state = run_extraction(state, llm)
    state = run_eligibility(state, llm, store)
    state = run_fraud_check(state)
    state = run_decision(state)
    print(state.trace[-1])