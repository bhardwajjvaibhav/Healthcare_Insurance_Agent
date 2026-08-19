"""
Synthetic policy documents — the "knowledge base" the eligibility agent
retrieves against instead of guessing coverage from the model's memory.

Deliberately covers the procedure codes in our eval set:
  99213 -> office visit, routinely covered, no preauth
  83036 -> lab test, routinely covered, no preauth
  72148 -> MRI lumbar spine, covered but REQUIRES preauth (CLM-003 has none on file)
  29881 -> knee arthroscopy, covered, no preauth required

Note there is deliberately NO policy document for some hypothetical code
(e.g. an experimental procedure) — that gap is what exercises the
"no relevant policy found -> don't guess" retrieval-confidence guard.
"""

from schemas.policy import PolicyDocument

POLICY_DOCUMENTS: list[PolicyDocument] = [
    PolicyDocument(
        policy_id="POL-99213",
        procedure_code="99213",
        plan_name="Standard PPO",
        requires_preauth=False,
        text=(
            "CPT 99213 (established patient office visit, low complexity) is "
            "covered under the Standard PPO plan at 100% after copay. No prior "
            "authorization is required for routine office visits."
        ),
    ),
    PolicyDocument(
        policy_id="POL-83036",
        procedure_code="83036",
        plan_name="Standard PPO",
        requires_preauth=False,
        text=(
            "CPT 83036 (hemoglobin A1C test) is covered under the Standard PPO "
            "plan as a routine diagnostic lab test. No prior authorization required."
        ),
    ),
    PolicyDocument(
        policy_id="POL-72148",
        procedure_code="72148",
        plan_name="Standard PPO",
        requires_preauth=True,
        text=(
            "CPT 72148 (MRI, lumbar spine, without contrast) is covered under "
            "the Standard PPO plan ONLY with prior authorization on file. Claims "
            "submitted without a valid preauth number will be denied pending "
            "retroactive authorization review."
        ),
    ),
    PolicyDocument(
        policy_id="POL-29881",
        procedure_code="29881",
        plan_name="Standard PPO",
        requires_preauth=False,
        text=(
            "CPT 29881 (knee arthroscopy with meniscectomy) is covered under "
            "the Standard PPO plan for members with a documented diagnosis of "
            "meniscal injury. No prior authorization required for this procedure."
        ),
    ),
]