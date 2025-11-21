from fastapi import FastAPI, Body
from pydantic import BaseModel
from typing import List, Optional
import re

app = FastAPI(title="S4HANA FIN Migration Remediator", version="2.0")

# ---------------------------------------------------------------------------
# STRICT REPLACEMENT MAP (from your table, 100% preserved)
# ---------------------------------------------------------------------------
REPLACEMENTS = {
    "FCV3": "This tcode is obsolete",
    "F04N": "FAGL_FCV (TA) - Foreign Currency Valuation",
    "F05N": "FAGL_FCV (TA) - Foreign Currency Valuation",
    "FS01": "FS00 (TA) - Create G/L Accounts",
    "FS02": "FS00 (TA) - Change G/L Accounts",
    "FS03": "FS00 (TA) - Display G/L Accounts",
    "KA01": "FS00 (TA) - Create Primary Cost Element; Account/Cost Element unification",
    "KA02": "FS00 (TA) - Change Cost Element; Account/Cost Element unification",
    "KA03": "FS00 (TA) - Display Cost Element; Account/Cost Element unification",
    "KA06": "FS00 (TA) - Create Secondary Cost Element; Account/Cost Element unification",
    "KP06": "FCOM_IP_CC_COSTELEM01 (WEB DYN) - Change Cost and Activity Inputs; only SFIN",
    "KP07": "FCOM_IP_CC_COSTELEM01 (WEB DYN) - Display Cost and Activity Inputs; only SFIN",
    "KP65": "FCOM_IP_CC_COSTELEM01 (WEB DYN) - Create Cost Planning Layout; only SFIN",
    "KP66": "FCOM_IP_CC_COSTELEM01 (WEB DYN) - Change Cost Planning Layout; only SFIN",
    "KP67": "FCOM_IP_CC_COSTELEM01 (WEB DYN) - Display Cost Planning Layout; only SFIN",
    "CJ40": "FCOM_IP_PROJ_OVERALL01 (WEB DYN) - Change Project Plan; only SFIN",
    "CJ41": "FCOM_IP_PROJ_OVERALL01 (WEB DYN) - Display Project Plan; only SFIN",
    "CJ42": "FCOM_IP_PROJ_OVERALL01 (WEB DYN) - Change Project Revenues; only SFIN",
    "CJ43": "FCOM_IP_PROJ_OVERALL01 (WEB DYN) - Display Project Revenues; only SFIN",
    "CJR2": "FCOM_IP_PROJ_COSTELEM01 (WEB DYN) - PS: Change plan CElem/Activity input; only SFIN",
    "CJR3": "FCOM_IP_PROJ_COSTELEM01 (WEB DYN) - PS: Display plan CElem/Activity input; only SFIN",
    "CJR4": "FCOM_IP_PROJ_COSTELEM01 (WEB DYN) - PS: Change plan primary cost element; only SFIN",
    "CJR5": "FCOM_IP_PROJ_COSTELEM01 (WEB DYN) - PS: Display plan primary cost element; only SFIN",
    "CJR6": "FCOM_IP_PROJ_COSTELEM01 (WEB DYN) - PS: Change activity input planning; only SFIN",
    "KPF6": "FCOM_IP_ORD_COSTELEM01 (WEB DYN) - Change CElem/Activity Input Planning; only SFIN",
    "KPF7": "FCOM_IP_ORD_COSTELEM01 (WEB DYN) - Display CElem./Activity Input Planning; only SFIN",
    "KO14": "FCOM_IP_ORD_COSTELEM01 (WEB DYN) - Copy Planning for Internal Orders; only SFIN",
    "KPG7": "FCOM_IP_ORD_COSTELEM01 (WEB DYN) - Display Cost Planning Layout; only SFIN",
    "CK11": "CK11N (TA) - Create Product Cost Estimate",
    "CK13": "CK13N (TA) - Display Product Cost Estimate",
    "CK41": "CK40N (TA) - Create Costing Run",
    "CK42": "CK40N (TA) - Change Costing Run",
    "CK43": "CK40N (TA) - Display Costing Run",
    "CK60": "CK40N (TA) - Preselection for Material/Plant",
    "CK62": "CK40N (TA) - Find Structure: BOM Explosion",
    "CK64": "CK40N (TA) - Run: Cost Estimate of Objects",
    "CK66": "CK40N (TA) - Mark Run for Release",
    "CK68": "CK40N (TA) - Release Costing Run",
    "CK74": "CK74N (TA) - Create Additive Costs",
    "KB11": "KB11N (TA) - Enter Reposting of Primary Costs",
    "KB21": "KB21N (TA) - Enter Activity Allocation",
    "KB31": "KB31N (TA) - Enter Statistical Key Figures",
    "KB33": "KB33N (TA) - Display Statistical Key Figures",
    "KB34": "KB34N (TA) - Reverse Statistical Key Figures",
    "KB51": "KB51N (TA) - Enter Activity Posting",
    "KE21": "KE21N (TA) - Create CO-PA line item",
    "KE23": "KE24 (TA) - Display CO-PA line item",
    "KKE1": "CKUC (TA) - Add Base Planning Object",
    "KKE2": "CKUC (TA) - Change Base Planning Object",
    "KKE3": "CKUC (TA) - Display Base Planning Object",
    "KKEC": "CKUC (TA) - Compare Base Object - Unit Cost Est.",
    "KKED": "CKUC (TA) - BOM for Base Planning Objects",
    "KKB4": "CKUC (TA) - Itemization for Base Planning Object",
    "KKBF": "KKR0 (TA) - Order Selection (Classification)",
    "KKPHIE": "CKMDUVMAT/CKMDUVACT (TA) - Cost Object Hierarchy; Actual Cost Distribution",
    "KKP2": "CKMDUVMAT/CKMDUVACT (TA) - Change Hierarchy Master Record",
    "KKP4": "CKMDUVMAT/CKMDUVACT (TA) - Display Cost Object Hierarchy",
    "KKP6": "CKMDUVMAT/CKMDUVACT (TA) - Cost Object: Analysis",
    "KKPX": "CKMDUVMAT/CKMDUVACT (TA) - Actual Cost Distribution: Cost Obj.",
    "KKPY": "CKMDUVMAT/CKMDUVACT (TA) - Actual Cost Distribution: Cost Obj.",
    "CPV1": "KSV1 (TA) - Create Distribution Cycle",
    "CPV2": "KSV2 (TA) - Change Distribution Cycle",
    "CPV3": "KSV3 (TA) - Display Distribution Cycle",
    "CPV5": "KSV5 (TA) - Run Distribution Cycle",
    "CPP1": "KSU1 (TA) - Create Assessment Cycle",
    "CPP2": "KSU2 (TA) - Change Assessment Cycle",
    "CPP3": "KSU3 (TA) - Display Assessment Cycle",
    "CPP5": "KSU5 (TA) - Run Assessment Cycle",
    "CPC1": "KSC1 (TA) - Create Indirect Activity Allocation Cycle",
    "CPC2": "KSC2 (TA) - Change Indirect Activity Allocation Cycle",
    "CPC3": "KSC3 (TA) - Display Indirect Activity Allocation Cycle",
    "CPC5": "KSC5 (TA) - Run Indirect Activity Allocation Cycle",
    "CPII": "KSII (TA) - Calculate Activity Prices",
    "RFDOPO10": "RFDEPL00 (PROG) - Program replacement",
    "F.24": "FINT (TA) - A/R: Interest for Days Overdue",
    "F.2A": "FINT (TA) - A/R Overdue Interest: Post (Without OI)",
    "F.2B": "FINT (TA) - A/R Overdue Interest: Post (with OI)",
    "F.2C": "FINT (TA) - Calculate customer interest on arrears",
    "F.4A": "FINTAP (TA) - Vendor Interest: Post (without OI)",
    "F.4B": "FINTIAP (TA) - Vendor Interest: Post (with OI)",
    "F.4C": "FINTAP (TA) - Vendor Interest: without postings",
    "FA39": "FINT (TA) - Item Interest Calculation",
    "F.47": "FINTAP (TA) - Vendors: Interest on arrears",
    "RFFOD__L": "PMW - Germany Payment Medium (Z1 Form)",
    "RFFOD__S": "PMW - International Payment Medium - Check",
    "RFFOUS_T": "PMW - USA ACH Format",
    "RFFOM200": "PMW - SWIFT MT200",
    "RFFOM202": "PMW - SWIFT MT202",
    "RFFOM210": "PMW - SWIFT MT210",
    "RAGITT01": "S_ALR_87011990 (TRAN) - Asset History Sheet",
    "FAGL_FC_VAL": "FAGL_FCV (TRAN) - FC Valuation",
    "S_PL0_86000030": "FIS_FPM_GRID_GLACC_BAL (WEB DYN) - G/L Account Balances",
    "S_PCO_36000218": "FCOM_FIS_AR_OVP (WEB DYN) - Receivables Segment",
    "S_PCO_36000219": "FCOM_FIS_AP_OVP (WEB DYN) - Payables Segment",
    "S_ALR_87012326": "FCOM_FIS_GLACCOUNT_OVP (WEB DYN)",
    "S_E38_98000088": "F0926 (FIORI) - Profit Center Plan/Actual",
    "S_E38_98000089": "F0932 (FIORI) - Profit Center Plan/Actual Current Year",
    "S_AC0_52000887": "Receivables Profit Center (WEB DYN)",
    "S_AC0_52000888": "Payables Profit Center (WEB DYN)",
    "S_ALR_87100992": "No replacement - Account Assignment Manual"
}


# ---------------------------------------------------------------------------
# REFERENCE-STYLE MODELS
# ---------------------------------------------------------------------------
class Finding(BaseModel):
    prog_name: Optional[str] = None
    incl_name: Optional[str] = None
    types: Optional[str] = None
    blockname: Optional[str] = None
    starting_line: Optional[int] = None
    ending_line: Optional[int] = None
    issues_type: Optional[str] = None
    severity: Optional[str] = "error"
    message: Optional[str] = None
    suggestion: Optional[str] = None
    snippet: Optional[str] = None


class Unit(BaseModel):
    pgm_name: str
    inc_name: str
    type: str
    name: Optional[str] = ""
    code: Optional[str] = ""
    findings: Optional[List[Finding]] = None


# ---------------------------------------------------------------------------
# HELPERS
# ---------------------------------------------------------------------------
def get_line_number(text: str, pos: int) -> int:
    return text.count("\n", 0, pos) + 1


def extract_line(text: str, pos: int) -> str:
    s = text.rfind("\n", 0, pos) + 1
    e = text.find("\n", pos)
    if e == -1:
        e = len(text)
    return text[s:e].strip()


# ---------------------------------------------------------------------------
# BUILD REGEX FOR ANY USE OF OBSOLETE FIN OBJECT
# Matches:
#   CALL TRANSACTION 'FS01'
#   SUBMIT F05N
#   'F05N'
# ---------------------------------------------------------------------------
FIN_PATTERN = "|".join(re.escape(k) for k in REPLACEMENTS.keys())

FIN_RE = re.compile(
    rf"(?P<full>(CALL\s+TRANSACTION\s+['\"]?(?P<obj>{FIN_PATTERN})['\"]?)"
    rf"|(SUBMIT\s+(?P<obj2>{FIN_PATTERN}))"
    rf"|(['\"](?P<obj3>{FIN_PATTERN})['\"]))",
    re.IGNORECASE
)


# ---------------------------------------------------------------------------
# CORE SCAN LOGIC (REFERENCE STYLE)
# ---------------------------------------------------------------------------
def scan_unit(unit: Unit) -> Unit:
    src = unit.code or ""
    findings: List[Finding] = []

    for m in FIN_RE.finditer(src):
        obj = (
            m.group("obj")
            or m.group("obj2")
            or m.group("obj3")
        )

        suggestion = REPLACEMENTS.get(obj.upper(), None)

        findings.append(Finding(
            prog_name=unit.pgm_name,
            incl_name=unit.inc_name,
            types=unit.type,
            blockname=unit.name,
            starting_line=get_line_number(src, m.start()),
            ending_line=get_line_number(src, m.start()),
            issues_type="FIN_ObsoleteObject",
            severity="error",
            message=f"Obsolete FIN migration object '{obj}' used.",
            suggestion=suggestion,
            snippet=extract_line(src, m.start())
        ))

    unit.findings = findings
    return unit


# ---------------------------------------------------------------------------
# ENDPOINTS (REFERENCE STYLE)
# ---------------------------------------------------------------------------
@app.post("/remediate-array", response_model=List[Unit])
async def remediate_array(units: List[Unit] = Body(...)):
    results = []
    for u in units:
        res = scan_unit(u)
        if res.findings:
            results.append(res)
    return results


@app.post("/remediate", response_model=Unit)
async def remediate_single(unit: Unit = Body(...)):
    return scan_unit(unit)


@app.get("/health")
async def health():
    return {"ok": True, "rule": "FIN-MIGRATION"}
