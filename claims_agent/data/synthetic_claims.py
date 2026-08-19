"""
Synthetic claim documents.

This isn't just sample data — it's a small eval set. Each entry is picked
to exercise a specific branch of the graph:

  CLM-001  -> clean, should auto-approve
  CLM-002  -> messy OCR text, low extraction confidence -> human review
  CLM-003  -> procedure not covered without preauth, no preauth on file -> deny
  CLM-004  -> duplicate/billing-outlier pattern -> fraud flag -> human review

Any time you change a prompt or a threshold later, re-run this set and
check nothing regressed.
"""

from schemas.claim import RawClaimDocument

SYNTHETIC_CLAIMS: list[RawClaimDocument] = [
    RawClaimDocument(
        document_id="CLM-001",
        source="edi_837",
        raw_text="""
        CLAIM ID: CLM-001
        PATIENT: Priya Sharma, DOB 1990-04-12
        MEMBER ID: MB-88213
        PROVIDER NPI: 1234567890
        DIAGNOSIS: J06.9 (acute upper respiratory infection)
        PROCEDURE: 99213 (office visit, established patient)
        DATE OF SERVICE: 2026-07-10
        BILLED AMOUNT: 145.00
        """,
    ),
    RawClaimDocument(
        document_id="CLM-002",
        source="fax_ocr",
        raw_text="""
        CL4IM ID: CLM-OO2 patient: R@hul Verma d.o.b ~ 1985/11/2?
        memb3r: MB77.4 12 provider npi 98765432lO
        dx: E11.9 rrocedure: 8385~ svc date: 2O26-O7-O5 amt: $89O
        [OCR quality degraded - low confidence extraction expected]
        """,
    ),
    RawClaimDocument(
        document_id="CLM-003",
        source="web_portal",
        raw_text="""
        CLAIM ID: CLM-003
        PATIENT: Ananya Iyer, DOB 1978-02-20
        MEMBER ID: MB-55019
        PROVIDER NPI: 1122334455
        DIAGNOSIS: M54.5 (low back pain)
        PROCEDURE: 72148 (MRI lumbar spine without contrast)
        DATE OF SERVICE: 2026-07-12
        BILLED AMOUNT: 2400.00
        NOTE: No prior authorization number on file.
        """,
    ),
    RawClaimDocument(
        document_id="CLM-004",
        source="edi_837",
        raw_text="""
        CLAIM ID: CLM-004
        PATIENT: Vikram Nair, DOB 1995-09-30
        MEMBER ID: MB-31207
        PROVIDER NPI: 1234567890
        DIAGNOSIS: M25.561 (pain in right knee)
        PROCEDURE: 29881 (knee arthroscopy)
        DATE OF SERVICE: 2026-07-14
        BILLED AMOUNT: 8900.00
        NOTE: Same procedure code and provider NPI billed twice this week
        for this member at different facilities.
        """,
    ),
]