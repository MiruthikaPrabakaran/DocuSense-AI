"""Template families and fictional entity pools for synthetic document generation.

All entities, organizations, addresses, emails, and identifiers are strictly
fictional and use unmistakable synthetic placeholders so no real personal
information or real-looking credentials can be generated.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta
import random
from typing import Callable

from ml import CATEGORY_TO_ID

# Safe unmistakable placeholders (must never resemble real credentials)
SAFE_PHONE = "+91-XXXXX-XXXXX"
SAFE_IFSC = "SYNTH0000000"
SAFE_ACCOUNT = "XXXX-XXXX-XXXX"
SAFE_AADHAAR_MASK = "XXXX-XXXX-0000"

FIRST_NAMES = (
    "Aarav", "Meera", "Rohan", "Ananya", "Vikram", "Kavya", "Siddharth",
    "Priya", "Karthik", "Nandini", "Arjun", "Divya", "Pranav", "Sneha",
    "Harish", "Lakshmi", "Nikhil", "Pooja", "Varun", "Shruti",
)

LAST_NAMES = (
    "Deshmukh", "Krishnan", "Kulkarni", "Subramanian", "Menon", "Rao",
    "Chatterjee", "Nair", "Joshi", "Iyer", "Patel", "Verma", "Bhat",
    "Reddy", "Sen", "Pillai", "Kamble", "Sundaram",
)

CITIES = (
    ("Vindhyapur", "Madhya Pradesh", "000101"),
    ("Kaverinagar", "Tamil Nadu", "000204"),
    ("Sahyadripur", "Maharashtra", "000308"),
    ("Narmadabad", "Gujarat", "000412"),
    ("Deccanpet", "Telangana", "000516"),
    ("Malabarwadi", "Kerala", "000620"),
    ("Gomtinagar Synthetic", "Uttar Pradesh", "000724"),
    ("Tungabhadra Layout", "Karnataka", "000828"),
)

STREETS = (
    "14 Maple Crescent", "28 Cedar Block B", "7 Lotus Enclave",
    "42 Banyan Avenue", "19 Silver Oak Lane", "53 Riverfront Sector 4",
    "88 Heritage Courtyard", "11 Palm Grove Extension",
)

BANKS = (
    "Aurelia National Bank",
    "Vindhya Mercantile Bank",
    "Sahyadri Peoples Co-op Bank",
    "Kaveri Horizon Finance Bank",
)

COLLEGES = (
    "Kaveri Institute of Theoretical Sciences",
    "Vindhya Technological University",
    "Narmada National College of Engineering",
    "Deccan Academy of Computing & Mathematics",
)

CLINICS = (
    "Deccan Metro Care Hospital",
    "Sahyadri Polyclinic & Diagnostics",
    "Kaveri Community Health Centre",
)

MUNICIPAL_BODIES = (
    "Vindhyapur Municipal Corporation",
    "Kaverinagar Civic & Revenue Authority",
    "Sahyadri Urban Development Board",
    "Narmada District Revenue Office",
)

EMAIL_DOMAINS = ("example.invalid", "docusense-synth.test")


@dataclass(frozen=True)
class FictionalEntity:
    """Bundle of strictly fictional personal and institutional attributes."""

    holder_name: str
    guardian_name: str
    dob: date
    email: str
    address: str
    city: str
    state: str
    bank_name: str
    college_name: str
    clinic_name: str
    municipal_body: str
    issue_date: date
    expiry_date: date | None


@dataclass(frozen=True)
class TemplateSpec:
    """Metadata and builder binding for one independent template family."""

    template_id: str
    category: str
    label_id: int
    split_group: str  # "train" | "val" | "test"
    builder: Callable[[random.Random, int, FictionalEntity], tuple[str, dict]]


def _format_date(d: date, rng: random.Random) -> str:
    """Format a date across realistic regional and ISO styles."""
    fmt = rng.choice(("%d/%m/%Y", "%d-%b-%Y", "%Y-%m-%d", "%B %d, %Y"))
    return d.strftime(fmt)


def sample_entity(rng: random.Random, doc_index: int) -> FictionalEntity:
    """Create a fictional entity bundle with zero real PII."""
    first = rng.choice(FIRST_NAMES)
    last = rng.choice(LAST_NAMES)
    guardian_first = rng.choice(FIRST_NAMES)
    city, state, pin = rng.choice(CITIES)
    street = rng.choice(STREETS)
    domain = rng.choice(EMAIL_DOMAINS)

    dob = date(rng.randint(1975, 2003), rng.randint(1, 12), rng.randint(1, 28))
    issue = date(rng.randint(2019, 2026), rng.randint(1, 12), rng.randint(1, 28))
    has_expiry = rng.random() > 0.2
    expiry = issue + timedelta(days=rng.randint(180, 3650)) if has_expiry else None

    email_handle = f"{first.lower()}.{last.lower()}.{doc_index:03d}"
    return FictionalEntity(
        holder_name=f"{first} {last}",
        guardian_name=f"{guardian_first} {last}",
        dob=dob,
        email=f"{email_handle}@{domain}",
        address=f"{street}, {city}, {state} - {pin}",
        city=city,
        state=state,
        bank_name=rng.choice(BANKS),
        college_name=rng.choice(COLLEGES),
        clinic_name=rng.choice(CLINICS),
        municipal_body=rng.choice(MUNICIPAL_BODIES),
        issue_date=issue,
        expiry_date=expiry,
    )


def _synth_ref(prefix: str, doc_index: int) -> str:
    """Return an unmistakable synthetic reference identifier."""
    return f"SYNTH-{prefix}-{doc_index:06d}"


def _base_metadata(
    entity: FictionalEntity,
    doc_number: str | None = None,
    issuing_org: str | None = None,
    ifsc_code: str | None = None,
    account_number: str | None = None,
    survey_number: str | None = None,
) -> dict:
    """Build normalized metadata ground truth for extractor validation."""
    return {
        "holder_name": entity.holder_name,
        "doc_number": doc_number,
        "issue_date": entity.issue_date.isoformat(),
        "expiry_date": entity.expiry_date.isoformat() if entity.expiry_date else None,
        "ifsc_code": ifsc_code,
        "account_number": account_number,
        "survey_number": survey_number,
        "issuing_org": issuing_org,
    }


def _pick_clauses(rng: random.Random, pool: tuple[str, ...], min_k: int = 2) -> str:
    """Sample a varied subset and order of clauses to prevent near-duplicate clones."""
    k = rng.randint(min_k, len(pool))
    chosen = rng.sample(pool, k=k)
    return "\n".join(f"- {item}" for item in chosen)


# =============================================================================
# 1. IDENTITY & KYC (4 train / 2 val / 2 test)
# =============================================================================

def _build_kyc_national_id(rng: random.Random, idx: int, e: FictionalEntity) -> tuple[str, dict]:
    doc_no = SAFE_AADHAAR_MASK
    clauses = _pick_clauses(rng, (
        "This synthetic civic identity abstract is issued solely for digital record demonstration.",
        "Holder is advised to update residential address records upon relocation within 90 days.",
        "Biometric and demographic verification status: Placeholder Specimen (Unverified).",
        "Printed identification number remains masked in public previews for holder privacy.",
    ))
    text = (
        f"NATIONAL CIVIC IDENTITY REGISTRY — CITIZEN IDENTITY EXTRACT\n"
        f"Name: {e.holder_name}\n"
        f"C/O: {e.guardian_name}\n"
        f"DOB: {_format_date(e.dob, rng)} | Gender: {rng.choice(('Female', 'Male', 'Other'))}\n"
        f"Address: {e.address}\n"
        f"Civic ID Number: {doc_no}\n"
        f"Issue Date: {_format_date(e.issue_date, rng)} | Contact: {SAFE_PHONE}\n"
        f"Notes:\n{clauses}"
    )
    return text, _base_metadata(e, doc_number=doc_no, issuing_org="National Civic Identity Registry")


def _build_kyc_tax_pan(rng: random.Random, idx: int, e: FictionalEntity) -> tuple[str, dict]:
    doc_no = _synth_ref("TAX", idx)
    text = (
        f"CENTRAL DIRECT TAXATION BOARD (FICTIONAL SPECIMEN)\n"
        f"PERMANENT TAX ACCOUNT CARD RECORD\n"
        f"Account Holder Name : {e.holder_name}\n"
        f"Parent / Guardian   : {e.guardian_name}\n"
        f"Date of Birth       : {_format_date(e.dob, rng)}\n"
        f"Tax Identifier      : {doc_no}\n"
        f"Registered Email    : {e.email}\n"
        f"Issuance Date       : {_format_date(e.issue_date, rng)}\n"
        f"Status              : Active Taxpayer Profile ({rng.choice(('Individual', 'Salaried', 'Self-Employed'))})\n"
        f"Quote {doc_no} in all statutory financial filings and bank KYC submissions."
    )
    return text, _base_metadata(e, doc_number=doc_no, issuing_org="Central Direct Taxation Board")


def _build_kyc_passport_bio(rng: random.Random, idx: int, e: FictionalEntity) -> tuple[str, dict]:
    doc_no = _synth_ref("PASS", idx)
    exp = e.expiry_date or (e.issue_date + timedelta(days=3650))
    ent = FictionalEntity(**{**e.__dict__, "expiry_date": exp})
    remarks = _pick_clauses(rng, (
        "Passport booklet valid for international travel subject to destination visa regulations.",
        "Emergency contact phone on file: " + SAFE_PHONE,
        "Previous booklet reference cancelled upon renewal issuance.",
        "Place of Issue: Regional Passport Office " + ent.city,
    ))
    text = (
        f"REPUBLIC PASSPORT OFFICE — TRAVEL DOCUMENT BIO DATA\n"
        f"Type: P | Country Code: SYN | Passport No: {doc_no}\n"
        f"Surname / Given Name: {ent.holder_name}\n"
        f"Nationality: SYNTHETIC | Date of Birth: {_format_date(ent.dob, rng)}\n"
        f"Place of Birth: {ent.city}, {ent.state}\n"
        f"Date of Issue: {_format_date(ent.issue_date, rng)}\n"
        f"Date of Expiry: {_format_date(exp, rng)}\n"
        f"Residential Address: {ent.address}\n"
        f"Endorsements:\n{remarks}"
    )
    return text, _base_metadata(ent, doc_number=doc_no, issuing_org=f"Passport Office {ent.city}")


def _build_kyc_driving_license(rng: random.Random, idx: int, e: FictionalEntity) -> tuple[str, dict]:
    doc_no = _synth_ref("DL", idx)
    exp = e.expiry_date or (e.issue_date + timedelta(days=1825))
    ent = FictionalEntity(**{**e.__dict__, "expiry_date": exp})
    cov = rng.choice(("LMV, MCWG", "MCWG ONLY", "LMV-NT, TRANS"))
    text = (
        f"STATE TRANSPORT & LICENSING AUTHORITY — {ent.state.upper()}\n"
        f"DRIVING LICENCE EXTRACT\n"
        f"Licence Number: {doc_no}\n"
        f"Name: {ent.holder_name} (S/D/W of {ent.guardian_name})\n"
        f"DOB: {_format_date(ent.dob, rng)} | Blood Group: {rng.choice(('O+', 'A+', 'B+', 'AB+'))}\n"
        f"Authorised Vehicle Classes: {cov}\n"
        f"Issue Date: {_format_date(ent.issue_date, rng)} | Valid Till: {_format_date(exp, rng)}\n"
        f"Present Address: {ent.address}\n"
        f"Licensing Authority: RTO {ent.city}. Carry digital or physical card while driving."
    )
    return text, _base_metadata(ent, doc_number=doc_no, issuing_org=f"RTO {ent.city}")


def _build_kyc_bank_update_form(rng: random.Random, idx: int, e: FictionalEntity) -> tuple[str, dict]:
    doc_no = _synth_ref("KYC", idx)
    extra = _pick_clauses(rng, (
        "Risk Categorization: Low Risk Retail Customer.",
        "Proof of Identity Submitted: Masked Civic ID (" + SAFE_AADHAAR_MASK + ").",
        "Proof of Address Submitted: Municipal Utility Statement.",
        "Customer declares no change in beneficial ownership or PEP status.",
    ))
    text = (
        f"{e.bank_name.upper()} — PERIODIC CUSTOMER KYC RE-VERIFICATION FORM\n"
        f"Form Reference: {doc_no} | Branch: {e.city} Main\n"
        f"1. Customer Full Name: {e.holder_name}\n"
        f"2. Linked Account (Masked): {SAFE_ACCOUNT} | IFSC: {SAFE_IFSC}\n"
        f"3. Date of Birth: {_format_date(e.dob, rng)}\n"
        f"4. Current Address: {e.address}\n"
        f"5. Contact Details: Phone {SAFE_PHONE} | Email {e.email}\n"
        f"6. Occupation: {rng.choice(('Software Engineer', 'Researcher', 'Educator', 'Analyst'))}\n"
        f"7. Declaration Date: {_format_date(e.issue_date, rng)}\n"
        f"Verification Checklist:\n{extra}"
    )
    return text, _base_metadata(
        e, doc_number=doc_no, issuing_org=e.bank_name, ifsc_code=SAFE_IFSC, account_number=SAFE_ACCOUNT
    )


def _build_kyc_telecom_caf(rng: random.Random, idx: int, e: FictionalEntity) -> tuple[str, dict]:
    doc_no = _synth_ref("CAF", idx)
    text = (
        f"BHARAT SYNTHETIC TELECOM SERVICES — SUBSCRIBER CAF & KYC RECORD\n"
        f"CAF Serial No: {doc_no} | Activation Date: {_format_date(e.issue_date, rng)}\n"
        f"Subscriber Name: {e.holder_name}\n"
        f"Father/Spouse Name: {e.guardian_name}\n"
        f"Assigned Mobile Number (Masked): {SAFE_PHONE}\n"
        f"Local Residential Address: {e.address}\n"
        f"Alternate Email: {e.email}\n"
        f"KYC Document Type: Civic Identity Extract ({SAFE_AADHAAR_MASK})\n"
        f"E-KYC Timestamp: {_format_date(e.issue_date, rng)} | Circle: {e.state}\n"
        f"Customer Declaration: I confirm that the identity and address particulars above are accurate."
    )
    return text, _base_metadata(e, doc_number=doc_no, issuing_org="Bharat Synthetic Telecom Services")


def _build_kyc_voter_roll(rng: random.Random, idx: int, e: FictionalEntity) -> tuple[str, dict]:
    doc_no = _synth_ref("EPIC", idx)
    text = (
        f"ELECTORAL REGISTRATION OFFICE — VOTER IDENTITY CONFIRMATION SLIP\n"
        f"EPIC / Voter ID Reference: {doc_no}\n"
        f"Elector Name: {e.holder_name}\n"
        f"Relative Name: {e.guardian_name}\n"
        f"Assembly Constituency: {e.city} Central | Part No: {rng.randint(10, 240)}\n"
        f"Polling Station Address: {e.address}\n"
        f"Date of Birth: {_format_date(e.dob, rng)} | Roll Revision Date: {_format_date(e.issue_date, rng)}\n"
        f"Note: This slip confirms inclusion in the electoral roll and serves as identity/address reference."
    )
    return text, _base_metadata(e, doc_number=doc_no, issuing_org=f"Electoral Office {e.city}")


def _build_kyc_address_affidavit(rng: random.Random, idx: int, e: FictionalEntity) -> tuple[str, dict]:
    doc_no = _synth_ref("ADDR", idx)
    clauses = _pick_clauses(rng, (
        "The declarant has continuously resided at the stated premises for over 18 months.",
        "Supported by masked civic identity proof " + SAFE_AADHAAR_MASK + ".",
        "Issued for domestic banking, municipal, and utility onboarding purposes.",
        "Contact verification channel: " + SAFE_PHONE + " / " + e.email,
    ))
    text = (
        f"SELF-ATTESTED RESIDENTIAL ADDRESS & IDENTITY DECLARATION\n"
        f"Declaration ID: {doc_no} | Executed On: {_format_date(e.issue_date, rng)}\n"
        f"I, {e.holder_name}, son/daughter of {e.guardian_name}, born on {_format_date(e.dob, rng)}, "
        f"do hereby solemnly affirm that my current residential address is:\n"
        f"{e.address}\n"
        f"Supporting Particulars:\n{clauses}"
    )
    return text, _base_metadata(e, doc_number=doc_no, issuing_org="Self-Declaration / Notary Desk")


# =============================================================================
# 2. BANKING & FINANCE (4 train / 2 val / 2 test)
# =============================================================================

def _build_fin_savings_statement(rng: random.Random, idx: int, e: FictionalEntity) -> tuple[str, dict]:
    doc_no = _synth_ref("STMT", idx)
    opening = rng.randint(15000, 95000)
    salary = rng.randint(40000, 120000)
    rent = rng.randint(12000, 28000)
    grocery = rng.randint(2500, 8500)
    closing = opening + salary - rent - grocery
    text = (
        f"{e.bank_name.upper()} — MONTHLY SAVINGS ACCOUNT STATEMENT\n"
        f"Statement Ref: {doc_no} | Period Ending: {_format_date(e.issue_date, rng)}\n"
        f"Account Holder: {e.holder_name} | Account No: {SAFE_ACCOUNT}\n"
        f"Branch: {e.city} | IFSC: {SAFE_IFSC} | Phone: {SAFE_PHONE}\n"
        f"------------------------------------------------------------\n"
        f"Opening Balance: INR {opening:,.2f}\n"
        f"CR | Payroll Credit ({rng.choice(('TechNova', 'Meridian Labs', 'Apex Systems'))}) | +INR {salary:,.2f}\n"
        f"DR | Monthly Rent Transfer (NEFT) | -INR {rent:,.2f}\n"
        f"DR | Retail & Utility UPI Spend | -INR {grocery:,.2f}\n"
        f"Closing Balance: INR {closing:,.2f}\n"
        f"Please report any unauthorized debit within 30 days to customer care ({e.email})."
    )
    return text, _base_metadata(
        e, doc_number=doc_no, issuing_org=e.bank_name, ifsc_code=SAFE_IFSC, account_number=SAFE_ACCOUNT
    )


def _build_fin_loan_sanction(rng: random.Random, idx: int, e: FictionalEntity) -> tuple[str, dict]:
    doc_no = _synth_ref("LOAN", idx)
    principal = rng.randint(5, 45) * 100000
    roi = round(rng.uniform(8.15, 11.25), 2)
    tenure = rng.choice((60, 84, 120, 180, 240))
    clauses = _pick_clauses(rng, (
        "Disbursement is contingent on execution of loan hypothecation and ECS mandate.",
        "Prepayment charges on floating-rate individual facilities are waived.",
        "EMI auto-debit linked to account " + SAFE_ACCOUNT + " (IFSC: " + SAFE_IFSC + ").",
        "Sanction offer validity remains active for 90 days from the date of issue.",
    ))
    text = (
        f"{e.bank_name.upper()} — RETAIL CREDIT & LOAN SANCTION LETTER\n"
        f"Sanction Reference: {doc_no} | Date: {_format_date(e.issue_date, rng)}\n"
        f"Applicant: {e.holder_name}\n"
        f"Address: {e.address}\n"
        f"Facility Type: {rng.choice(('Home Loan', 'Education Loan', 'Vehicle Finance'))}\n"
        f"Sanctioned Principal: INR {principal:,.2f} | Interest Rate: {roi}% p.a. | Tenure: {tenure} months\n"
        f"Terms & Covenants:\n{clauses}"
    )
    return text, _base_metadata(
        e, doc_number=doc_no, issuing_org=e.bank_name, ifsc_code=SAFE_IFSC, account_number=SAFE_ACCOUNT
    )


def _build_fin_neft_advice(rng: random.Random, idx: int, e: FictionalEntity) -> tuple[str, dict]:
    doc_no = _synth_ref("NEFT", idx)
    amt = rng.randint(4500, 185000)
    text = (
        f"{e.bank_name.upper()} — ELECTRONIC FUND TRANSFER (NEFT/IMPS) ADVICE\n"
        f"UTR / Advice Reference: {doc_no}\n"
        f"Value Date: {_format_date(e.issue_date, rng)} | Settlement Status: COMPLETED\n"
        f"Remitter Name: {e.holder_name} | Debit Account: {SAFE_ACCOUNT}\n"
        f"Originating IFSC: {SAFE_IFSC}\n"
        f"Beneficiary Account: {SAFE_ACCOUNT} | Beneficiary IFSC: {SAFE_IFSC}\n"
        f"Transfer Amount: INR {amt:,.2f} | Mode: {rng.choice(('NEFT', 'RTGS', 'IMPS'))}\n"
        f"Remarks: {rng.choice(('Invoice Settlement', 'Tuition Remittance', 'Family Maintenance', 'Vendor Payment'))}\n"
        f"System-generated transaction confirmation; contact {e.email} for reconciliation queries."
    )
    return text, _base_metadata(
        e, doc_number=doc_no, issuing_org=e.bank_name, ifsc_code=SAFE_IFSC, account_number=SAFE_ACCOUNT
    )


def _build_fin_fd_receipt(rng: random.Random, idx: int, e: FictionalEntity) -> tuple[str, dict]:
    doc_no = _synth_ref("FDR", idx)
    exp = e.expiry_date or (e.issue_date + timedelta(days=365))
    ent = FictionalEntity(**{**e.__dict__, "expiry_date": exp})
    deposit = rng.randint(50000, 500000)
    rate = round(rng.uniform(6.4, 7.85), 2)
    text = (
        f"{ent.bank_name.upper()} — TERM / FIXED DEPOSIT RECEIPT\n"
        f"Deposit Certificate No: {doc_no} | Branch IFSC: {SAFE_IFSC}\n"
        f"Depositor Name: {ent.holder_name}\n"
        f"Linked Savings Account: {SAFE_ACCOUNT}\n"
        f"Principal Amount: INR {deposit:,.2f} | Interest Rate: {rate}% p.a.\n"
        f"Deposit Date: {_format_date(ent.issue_date, rng)} | Maturity Date: {_format_date(exp, rng)}\n"
        f"Maturity Instruction: {rng.choice(('Auto-Renew Principal & Interest', 'Credit Maturity Proceeds to Account'))}\n"
        f"Premature withdrawal subject to applicable penal interest schedule."
    )
    return text, _base_metadata(
        ent, doc_number=doc_no, issuing_org=ent.bank_name, ifsc_code=SAFE_IFSC, account_number=SAFE_ACCOUNT
    )


def _build_fin_credit_card_bill(rng: random.Random, idx: int, e: FictionalEntity) -> tuple[str, dict]:
    doc_no = _synth_ref("CC", idx)
    exp = e.expiry_date or (e.issue_date + timedelta(days=20))
    ent = FictionalEntity(**{**e.__dict__, "expiry_date": exp})
    total_due = rng.randint(4200, 68000)
    min_due = round(total_due * 0.05, 2)
    text = (
        f"{ent.bank_name.upper()} — CREDIT CARD MONTHLY BILLING STATEMENT\n"
        f"Statement ID: {doc_no} | Card Account: {SAFE_ACCOUNT}\n"
        f"Cardholder: {ent.holder_name} | Address: {ent.address}\n"
        f"Statement Date: {_format_date(ent.issue_date, rng)} | Payment Due Date: {_format_date(exp, rng)}\n"
        f"Total Amount Due: INR {total_due:,.2f} | Minimum Amount Due: INR {min_due:,.2f}\n"
        f"Credit Limit: INR 2,50,000.00 | Reward Points Balance: {rng.randint(400, 9500)}\n"
        f"Pay via NEFT using IFSC {SAFE_IFSC} before the due date to avoid late finance charges."
    )
    return text, _base_metadata(
        ent, doc_number=doc_no, issuing_org=ent.bank_name, ifsc_code=SAFE_IFSC, account_number=SAFE_ACCOUNT
    )


def _build_fin_tds_summary(rng: random.Random, idx: int, e: FictionalEntity) -> tuple[str, dict]:
    doc_no = _synth_ref("TDS", idx)
    gross = rng.randint(600000, 1800000)
    tax = round(gross * rng.uniform(0.06, 0.18), 2)
    text = (
        f"TAX DEDUCTION AT SOURCE (TDS) ANNUAL CERTIFICATE SUMMARY\n"
        f"Certificate Reference: {doc_no} | Issue Date: {_format_date(e.issue_date, rng)}\n"
        f"Deductee Name: {e.holder_name} | Tax Ref: {_synth_ref('TAX', idx)}\n"
        f"Deductor Bank / Employer: {e.bank_name} | IFSC: {SAFE_IFSC}\n"
        f"Assessment Period: FY 2025-26 | Quarter Summary: Q1–Q4 Consolidated\n"
        f"Total Amount Paid / Credited: INR {gross:,.2f}\n"
        f"Total Tax Deducted & Deposited: INR {tax:,.2f}\n"
        f"Verified against treasury challan ledger. Retain for annual income tax filing."
    )
    return text, _base_metadata(e, doc_number=doc_no, issuing_org=e.bank_name, ifsc_code=SAFE_IFSC)


def _build_fin_emi_schedule(rng: random.Random, idx: int, e: FictionalEntity) -> tuple[str, dict]:
    doc_no = _synth_ref("EMI", idx)
    emi = rng.randint(9500, 42000)
    text = (
        f"{e.bank_name.upper()} — LOAN REPAYMENT & AMORTIZATION SCHEDULE\n"
        f"Loan Account Ref: {doc_no} | Linked Account: {SAFE_ACCOUNT} | IFSC: {SAFE_IFSC}\n"
        f"Borrower: {e.holder_name} | Date Generated: {_format_date(e.issue_date, rng)}\n"
        f"Installment 01: Principal + Interest = INR {emi:,.2f} | Status: Paid\n"
        f"Installment 02: Principal + Interest = INR {emi:,.2f} | Status: Paid\n"
        f"Installment 03: Principal + Interest = INR {emi:,.2f} | Status: Scheduled\n"
        f"Repayment Bank: {e.bank_name}, {e.city}. Contact {e.email} for foreclosure quote."
    )
    return text, _base_metadata(
        e, doc_number=doc_no, issuing_org=e.bank_name, ifsc_code=SAFE_IFSC, account_number=SAFE_ACCOUNT
    )


def _build_fin_cheque_memo(rng: random.Random, idx: int, e: FictionalEntity) -> tuple[str, dict]:
    doc_no = _synth_ref("CHQ", idx)
    amt = rng.randint(5000, 75000)
    reason = rng.choice(("Drawer Signature Differs", "Funds Insufficient", "Post-Dated Instrument"))
    text = (
        f"{e.bank_name.upper()} — CLEARING HOUSE INSTRUMENT RETURN MEMO\n"
        f"Memo Reference: {doc_no} | Clearing Date: {_format_date(e.issue_date, rng)}\n"
        f"Payee / Account Holder: {e.holder_name}\n"
        f"Account Number: {SAFE_ACCOUNT} | Branch IFSC: {SAFE_IFSC}\n"
        f"Instrument Amount: INR {amt:,.2f}\n"
        f"Return Reason Code: {reason}\n"
        f"Please collect the physical cheque and memo from {e.city} clearing desk ({SAFE_PHONE})."
    )
    return text, _base_metadata(
        e, doc_number=doc_no, issuing_org=e.bank_name, ifsc_code=SAFE_IFSC, account_number=SAFE_ACCOUNT
    )


# =============================================================================
# 3. LAND & LEGAL / PROPERTY (4 train / 2 val / 2 test)
# =============================================================================

def _build_prop_rental_agreement(rng: random.Random, idx: int, e: FictionalEntity) -> tuple[str, dict]:
    doc_no = _synth_ref("LEASE", idx)
    survey_no = _synth_ref("SURV", idx)
    exp = e.expiry_date or (e.issue_date + timedelta(days=335))
    ent = FictionalEntity(**{**e.__dict__, "expiry_date": exp})
    rent = rng.randint(12000, 38000)
    deposit = rent * rng.choice((4, 6, 10))
    clauses = _pick_clauses(rng, (
        "The Lessee shall use the residential premises strictly for family habitation and not sub-let.",
        "Monthly electricity and municipal water charges shall be borne by the Lessee directly.",
        "Either party may terminate this Leave and License agreement with two months' written notice.",
        "Security deposit shall be refunded interest-free upon vacant possession and key handover.",
    ))
    text = (
        f"RESIDENTIAL LEAVE AND LICENSE / RENTAL AGREEMENT\n"
        f"Agreement Registration No: {doc_no} | Property Survey Ref: {survey_no}\n"
        f"Executed at {ent.city}, {ent.state} on {_format_date(ent.issue_date, rng)}\n"
        f"Lessor: {ent.guardian_name} | Lessee: {ent.holder_name}\n"
        f"Premises Schedule: {ent.address}\n"
        f"Commencement Date: {_format_date(ent.issue_date, rng)} | Expiry Date: {_format_date(exp, rng)}\n"
        f"Monthly License Fee: INR {rent:,.2f} | Refundable Security Deposit: INR {deposit:,.2f}\n"
        f"Covenants:\n{clauses}"
    )
    return text, _base_metadata(
        ent, doc_number=doc_no, issuing_org=f"Sub-Registrar {ent.city}", survey_number=survey_no
    )


def _build_prop_sale_deed(rng: random.Random, idx: int, e: FictionalEntity) -> tuple[str, dict]:
    doc_no = _synth_ref("DEED", idx)
    survey_no = _synth_ref("SURV", idx)
    price = rng.randint(25, 110) * 100000
    area = rng.randint(950, 2600)
    text = (
        f"CONVEYANCE & SALE DEED ABSTRACT — IMMOVABLE PROPERTY\n"
        f"Document Registration Number: {doc_no} | Date of Execution: {_format_date(e.issue_date, rng)}\n"
        f"Sub-Registrar Office: {e.city} South\n"
        f"Vendor: {e.guardian_name} | Vendee / Purchaser: {e.holder_name}\n"
        f"Schedule of Property: Survey No. {survey_no}, measuring {area} Sq. Ft., situated at {e.address}.\n"
        f"Total Sale Consideration: INR {price:,.2f} | Stamp Duty Paid: INR {int(price * 0.06):,.2f}\n"
        f"The Vendor hereby conveys absolute, marketable, and encumbrance-free title unto the Vendee."
    )
    return text, _base_metadata(
        e, doc_number=doc_no, issuing_org=f"Sub-Registrar {e.city}", survey_number=survey_no
    )


def _build_prop_tax_receipt(rng: random.Random, idx: int, e: FictionalEntity) -> tuple[str, dict]:
    doc_no = _synth_ref("PTAX", idx)
    survey_no = _synth_ref("SURV", idx)
    tax_amt = rng.randint(2400, 18500)
    text = (
        f"{e.municipal_body.upper()} — PROPERTY TAX ASSESSMENT & PAYMENT RECEIPT\n"
        f"Receipt No: {doc_no} | Assessment Year: 2025-26\n"
        f"Property Owner: {e.holder_name}\n"
        f"Property Address: {e.address}\n"
        f"Survey / Khata Number: {survey_no} | Ward Zone: Zone-{rng.randint(1, 12)}\n"
        f"Payment Date: {_format_date(e.issue_date, rng)} | Tax Paid: INR {tax_amt:,.2f}\n"
        f"Payment Mode: Online Portal | Receipt verified against municipal revenue demand register."
    )
    return text, _base_metadata(
        e, doc_number=doc_no, issuing_org=e.municipal_body, survey_number=survey_no
    )


def _build_prop_survey_patta(rng: random.Random, idx: int, e: FictionalEntity) -> tuple[str, dict]:
    doc_no = _synth_ref("PATTA", idx)
    survey_no = _synth_ref("SURV", idx)
    extent = round(rng.uniform(0.15, 2.40), 2)
    text = (
        f"REVENUE DEPARTMENT — LAND RECORD & SURVEY EXTRACT (PATTA / KHATA SPECIMEN)\n"
        f"Extract Certificate ID: {doc_no} | Issue Date: {_format_date(e.issue_date, rng)}\n"
        f"District / Taluk: {e.city}, {e.state}\n"
        f"Recorded Landholder: {e.holder_name} (C/O {e.guardian_name})\n"
        f"Survey Number: {survey_no} | Land Classification: {rng.choice(('Residential Wet/Dry', 'Urban Freehold'))}\n"
        f"Total Measured Extent: {extent} Hectares | Village Boundary: {e.city} North\n"
        f"Certified from digital revenue land registry by {e.municipal_body}."
    )
    return text, _base_metadata(
        e, doc_number=doc_no, issuing_org=e.municipal_body, survey_number=survey_no
    )


def _build_prop_noc(rng: random.Random, idx: int, e: FictionalEntity) -> tuple[str, dict]:
    doc_no = _synth_ref("NOC", idx)
    survey_no = _synth_ref("SURV", idx)
    text = (
        f"CO-OPERATIVE HOUSING SOCIETY — PROPERTY TRANSFER NO-OBJECTION CERTIFICATE\n"
        f"NOC Reference: {doc_no} | Date: {_format_date(e.issue_date, rng)}\n"
        f"Member Name: {e.holder_name} | Survey / Plot Ref: {survey_no}\n"
        f"Premises: {e.address}\n"
        f"This is to certify that all maintenance dues, municipal water charges, and sinking fund "
        f"contributions against the flat/plot above stand cleared up to {_format_date(e.issue_date, rng)}.\n"
        f"The managing committee has no objection to mortgage or transfer of ownership."
    )
    return text, _base_metadata(
        e, doc_number=doc_no, issuing_org="Sahyadri Housing Society", survey_number=survey_no
    )


def _build_prop_possession(rng: random.Random, idx: int, e: FictionalEntity) -> tuple[str, dict]:
    doc_no = _synth_ref("POSS", idx)
    survey_no = _synth_ref("SURV", idx)
    text = (
        f"PROPERTY ALLOTMENT & POSSESSION HANDOVER LETTER\n"
        f"Handover Deed Ref: {doc_no} | Handover Date: {_format_date(e.issue_date, rng)}\n"
        f"Allottee: {e.holder_name} | Plot / Survey No: {survey_no}\n"
        f"Unit Location: {e.address}\n"
        f"All milestone payments and structural inspection checks have been completed. Physical keys, "
        f"sanctioned floor plan copy, and utility meter transfer forms are handed over herewith."
    )
    return text, _base_metadata(
        e, doc_number=doc_no, issuing_org="Deccan Urban Estates", survey_number=survey_no
    )


def _build_prop_lease_renewal(rng: random.Random, idx: int, e: FictionalEntity) -> tuple[str, dict]:
    doc_no = _synth_ref("ADD", idx)
    survey_no = _synth_ref("SURV", idx)
    exp = e.expiry_date or (e.issue_date + timedelta(days=365))
    ent = FictionalEntity(**{**e.__dict__, "expiry_date": exp})
    text = (
        f"LEASE RENEWAL & RENT ESCALATION ADDENDUM\n"
        f"Addendum ID: {doc_no} | Survey Ref: {survey_no}\n"
        f"Landlord: {ent.guardian_name} | Tenant: {ent.holder_name}\n"
        f"Property: {ent.address}\n"
        f"Renewal Effective Date: {_format_date(ent.issue_date, rng)} | Revised Term End: {_format_date(exp, rng)}\n"
        f"Both parties mutually agree to extend the lease for 11 months with a 5% annual escalation "
        f"while preserving all original covenants of registration and peaceful enjoyment."
    )
    return text, _base_metadata(
        ent, doc_number=doc_no, issuing_org=f"Sub-Registrar {ent.city}", survey_number=survey_no
    )


def _build_prop_encumbrance(rng: random.Random, idx: int, e: FictionalEntity) -> tuple[str, dict]:
    doc_no = _synth_ref("EC", idx)
    survey_no = _synth_ref("SURV", idx)
    text = (
        f"OFFICE OF THE SUB-REGISTRAR — CERTIFICATE OF ENCUMBRANCE ON PROPERTY\n"
        f"EC Number: {doc_no} | Issue Date: {_format_date(e.issue_date, rng)}\n"
        f"Applicant: {e.holder_name} | Property Survey No: {survey_no}\n"
        f"Location: {e.address}\n"
        f"Search Period: 01-Jan-2015 to {_format_date(e.issue_date, rng)}\n"
        f"Encumbrance Summary: NIL adverse mortgages or court attachments recorded after prior sale deed."
    )
    return text, _base_metadata(
        e, doc_number=doc_no, issuing_org=f"Sub-Registrar {e.city}", survey_number=survey_no
    )


# =============================================================================
# 4. PERSONAL DOCUMENTS (4 train / 2 val / 2 test)
# =============================================================================

def _build_pers_marksheet(rng: random.Random, idx: int, e: FictionalEntity) -> tuple[str, dict]:
    doc_no = _synth_ref("MARK", idx)
    gpa = round(rng.uniform(7.4, 9.8), 2)
    text = (
        f"{e.college_name.upper()} — SEMESTER GRADE STATEMENT / TRANSCRIPT\n"
        f"Transcript Serial No: {doc_no} | Date of Result: {_format_date(e.issue_date, rng)}\n"
        f"Student Name: {e.holder_name} | Program: Integrated M.Sc. Theoretical Computer Science\n"
        f"Semester {rng.randint(1, 8)} Course Grades:\n"
        f"- Algorithms & Complexity Theory: {rng.choice(('A+', 'A', 'O'))}\n"
        f"- Statistical Machine Learning: {rng.choice(('A+', 'A', 'O'))}\n"
        f"- Linear Algebra & Optimization: {rng.choice(('A', 'A+', 'B+'))}\n"
        f"Cumulative Grade Point Average (CGPA): {gpa} / 10.00 | Result Status: PASS\n"
        f"Controller of Examinations, {e.city}."
    )
    return text, _base_metadata(e, doc_number=doc_no, issuing_org=e.college_name)


def _build_pers_degree(rng: random.Random, idx: int, e: FictionalEntity) -> tuple[str, dict]:
    doc_no = _synth_ref("DEG", idx)
    text = (
        f"{e.college_name.upper()} — PROVISIONAL DEGREE CERTIFICATE\n"
        f"Certificate No: {doc_no} | Convocation / Issue Date: {_format_date(e.issue_date, rng)}\n"
        f"This is to certify that {e.holder_name} has fulfilled all academic requirements prescribed "
        f"for the degree of {rng.choice(('Master of Science', 'Bachelor of Technology'))} "
        f"and is placed in First Class with Distinction.\n"
        f"Student Address on Record: {e.address}\n"
        f"Registrar Seal & Signature ({e.city})."
    )
    return text, _base_metadata(e, doc_number=doc_no, issuing_org=e.college_name)


def _build_pers_medical(rng: random.Random, idx: int, e: FictionalEntity) -> tuple[str, dict]:
    doc_no = _synth_ref("MED", idx)
    fee = rng.randint(850, 14500)
    text = (
        f"{e.clinic_name.upper()} — OUTPATIENT CONSULTATION & DIAGNOSTIC SUMMARY\n"
        f"Visit / Bill Reference: {doc_no} | Consultation Date: {_format_date(e.issue_date, rng)}\n"
        f"Patient Name: {e.holder_name} | DOB: {_format_date(e.dob, rng)} | Phone: {SAFE_PHONE}\n"
        f"Clinical Assessment: Routine annual wellness screening and blood panel review. Vitals stable.\n"
        f"Prescribed Regimen: Vitamin D3 supplement once weekly for 8 weeks; follow-up in 3 months.\n"
        f"Diagnostic & Pharmacy Charges Paid: INR {fee:,.2f}\n"
        f"Attending Physician: Dr. R. Menon | {e.city} Campus Clinic."
    )
    return text, _base_metadata(e, doc_number=doc_no, issuing_org=e.clinic_name)


def _build_pers_insurance(rng: random.Random, idx: int, e: FictionalEntity) -> tuple[str, dict]:
    doc_no = _synth_ref("POL", idx)
    exp = e.expiry_date or (e.issue_date + timedelta(days=365))
    ent = FictionalEntity(**{**e.__dict__, "expiry_date": exp})
    cover = rng.randint(3, 15) * 100000
    premium = rng.randint(6500, 24000)
    text = (
        f"SYNTHETIC SHIELD ASSURANCE CO. — PERSONAL HEALTH INSURANCE POLICY SCHEDULE\n"
        f"Policy Number: {doc_no} | Plan: Family Care Comprehensive\n"
        f"Insured Proposer: {ent.holder_name} | Email: {ent.email}\n"
        f"Residential Address: {ent.address}\n"
        f"Policy Start Date: {_format_date(ent.issue_date, rng)} | Policy Expiry Date: {_format_date(exp, rng)}\n"
        f"Sum Insured: INR {cover:,.2f} | Annual Premium Paid: INR {premium:,.2f}\n"
        f"Cashless hospitalisation helpline: {SAFE_PHONE}."
    )
    return text, _base_metadata(ent, doc_number=doc_no, issuing_org="Synthetic Shield Assurance Co.")


def _build_pers_travel(rng: random.Random, idx: int, e: FictionalEntity) -> tuple[str, dict]:
    doc_no = _synth_ref("TRV", idx)
    fare = rng.randint(3200, 11800)
    text = (
        f"DECCAN SKYWAYS — DOMESTIC FLIGHT E-TICKET & TRAVEL ITINERARY\n"
        f"Booking / PNR Reference: {doc_no} | Booking Date: {_format_date(e.issue_date, rng)}\n"
        f"Passenger Name: {e.holder_name} | Contact Email: {e.email}\n"
        f"Route: {e.city} (SYN) -> Bengaluru (BLR) | Cabin: Economy | Baggage: 15 kg Check-in\n"
        f"Total Fare Paid: INR {fare:,.2f} (Inclusive of Airport Taxes)\n"
        f"Carry a valid government-issued photo ID card for terminal security verification."
    )
    return text, _base_metadata(e, doc_number=doc_no, issuing_org="Deccan Skyways")


def _build_pers_offer_letter(rng: random.Random, idx: int, e: FictionalEntity) -> tuple[str, dict]:
    doc_no = _synth_ref("OFFER", idx)
    stipend = rng.randint(35000, 95000)
    text = (
        f"MERIDIAN ANALYTICS LABS — INTERNSHIP / EMPLOYMENT OFFER LETTER\n"
        f"Offer Reference: {doc_no} | Issue Date: {_format_date(e.issue_date, rng)}\n"
        f"Dear {e.holder_name},\n"
        f"We are pleased to offer you the position of Machine Learning Engineer Intern at our {e.city} office.\n"
        f"Monthly Stipend: INR {stipend:,.2f} | Work Mode: Hybrid | Duration: 6 Months\n"
        f"Please submit your signed acceptance and university bonafide confirmation to {e.email}."
    )
    return text, _base_metadata(e, doc_number=doc_no, issuing_org="Meridian Analytics Labs")


def _build_pers_resume(rng: random.Random, idx: int, e: FictionalEntity) -> tuple[str, dict]:
    doc_no = _synth_ref("CV", idx)
    skills = rng.choice((
        "Python, PyTorch, Scikit-learn, FastAPI, PostgreSQL",
        "Deep Learning, Hugging Face Transformers, React, Tailwind CSS",
        "Natural Language Processing, FAISS, OCR Pipelines, Git",
    ))
    text = (
        f"CURRICULUM VITAE — {e.holder_name.upper()}\n"
        f"Profile Ref: {doc_no} | Email: {e.email} | Phone: {SAFE_PHONE} | City: {e.city}\n"
        f"EDUCATION\n"
        f"Integrated M.Sc. Theoretical Computer Science, {e.college_name} (Updated {_format_date(e.issue_date, rng)})\n"
        f"TECHNICAL SKILLS\n"
        f"{skills}\n"
        f"PROJECTS & COURSEWORK\n"
        f"Built modular document classification, OCR, and grounded retrieval prototypes."
    )
    return text, _base_metadata(e, doc_number=doc_no, issuing_org=e.college_name)


def _build_pers_bonafide(rng: random.Random, idx: int, e: FictionalEntity) -> tuple[str, dict]:
    doc_no = _synth_ref("BONA", idx)
    text = (
        f"{e.college_name.upper()} — STUDENT BONAFIDE & CHARACTER CERTIFICATE\n"
        f"Certificate Ref: {doc_no} | Date: {_format_date(e.issue_date, rng)}\n"
        f"This is to certify that {e.holder_name} (C/O {e.guardian_name}) is a bonafide full-time "
        f"third-year student of Integrated M.Sc. Theoretical Computer Science at this institution.\n"
        f"Their conduct and academic standing have remained exemplary. Issued for passport/scholarship use."
    )
    return text, _base_metadata(e, doc_number=doc_no, issuing_org=e.college_name)


# =============================================================================
# 5. SPAM / JUNK (4 train / 2 val / 2 test — includes realistic hard negatives)
# =============================================================================

def _build_spam_kyc_phishing(rng: random.Random, idx: int, e: FictionalEntity) -> tuple[str, dict]:
    doc_no = _synth_ref("SPAM", idx)
    text = (
        f"URGENT ACTION REQUIRED: YOUR KYC VERIFICATION EXPIRES IN 24 HOURS!\n"
        f"Notice Ref: {doc_no} | Sent: {_format_date(e.issue_date, rng)}\n"
        f"Dear Valued User,\n"
        f"Our automated system flagged your KYC and bank account for immediate suspension today. "
        f"Click the unverified link below to re-submit your Aadhaar card, PAN details, and OTP "
        f"immediately at http://kyc-update-fast.example.invalid/verify-now to avoid account freeze!\n"
        f"Do not ignore this urgent warning! Reply to {e.email} or call {SAFE_PHONE} now."
    )
    return text, _base_metadata(e, doc_number=doc_no, issuing_org="Unverified Sender")


def _build_spam_fake_loan(rng: random.Random, idx: int, e: FictionalEntity) -> tuple[str, dict]:
    doc_no = _synth_ref("SPAM", idx)
    amt = rng.randint(5, 25) * 100000
    text = (
        f"CONGRATULATIONS! PRE-APPROVED INSTANT PERSONAL LOAN UP TO INR {amt:,.2f}!\n"
        f"Promo Code: {doc_no} | Offer Date: {_format_date(e.issue_date, rng)}\n"
        f"Zero paperwork! Zero CIBIL check! Receive funds directly in your bank account in 10 minutes!\n"
        f"Simply pay a small refundable processing fee today and forward your IFSC and account "
        f"details to unlock your guaranteed low-interest cash disbursement before midnight tonight.\n"
        f"Unsubscribe or claim immediately at http://instant-cash-offer.example.invalid."
    )
    return text, _base_metadata(e, doc_number=doc_no, issuing_org="Bulk Loan Marketing")


def _build_spam_plot_flyer(rng: random.Random, idx: int, e: FictionalEntity) -> tuple[str, dict]:
    doc_no = _synth_ref("SPAM", idx)
    text = (
        f"MEGA WEEKEND REAL ESTATE BONANZA — 3X GUARANTEED RETURN HIGHWAY PLOTS!\n"
        f"Flyer Ref: {doc_no} | Campaign Date: {_format_date(e.issue_date, rng)}\n"
        f"Limited-period booking open near {e.city} Expressway! Book a luxury villa plot with "
        f"just 5% token booking and receive a FREE gold coin and zero stamp-duty cashback!\n"
        f"Hurry—only 4 corner plots remaining at pre-launch discount prices. Call {SAFE_PHONE} "
        f"for complimentary site-visit cab pickup this Sunday!"
    )
    return text, _base_metadata(e, doc_number=doc_no, issuing_org="Promotional Realty Blast")


def _build_spam_lottery(rng: random.Random, idx: int, e: FictionalEntity) -> tuple[str, dict]:
    doc_no = _synth_ref("SPAM", idx)
    prize = rng.randint(10, 50) * 100000
    text = (
        f"OFFICIAL INTERNATIONAL LUCKY DRAW WINNER NOTIFICATION\n"
        f"Ticket Batch: {doc_no} | Draw Date: {_format_date(e.issue_date, rng)}\n"
        f"Your email address {e.email} was randomly selected as the Grand Winner of INR {prize:,.2f}!\n"
        f"To release your prize payout, reply immediately with your full name, postal address, "
        f"and wire the clearance handling charge within 48 hours or forfeit your winnings forever."
    )
    return text, _base_metadata(e, doc_number=doc_no, issuing_org="Global Sweepstakes Desk")


def _build_spam_card_upgrade(rng: random.Random, idx: int, e: FictionalEntity) -> tuple[str, dict]:
    doc_no = _synth_ref("SPAM", idx)
    pts = rng.randint(15000, 49000)
    text = (
        f"FINAL REMINDER: {pts:,} REWARD POINTS EXPIRE TONIGHT — CLAIM CASH VOUCHER!\n"
        f"Campaign ID: {doc_no} | Date: {_format_date(e.issue_date, rng)}\n"
        f"Your platinum credit card loyalty bonus worth INR 12,500 is waiting for activation. "
        f"Upgrade lifetime-free today and redeem instant cashback by entering your CVV and expiry "
        f"at http://rewards-redeem-portal.example.invalid before 11:59 PM!"
    )
    return text, _base_metadata(e, doc_number=doc_no, issuing_org="Card Rewards Promo")


def _build_spam_crypto_newsletter(rng: random.Random, idx: int, e: FictionalEntity) -> tuple[str, dict]:
    doc_no = _synth_ref("SPAM", idx)
    clauses = _pick_clauses(rng, (
        "Secret AI trading bots promising 40% weekly passive returns with zero market risk.",
        "Join our VIP Telegram signal group today for guaranteed 100x altcoin alerts.",
        "Exclusive early-bird token presale closing in 3 hours — deposit USDT now.",
        "Disclaimer: unsolicited commercial newsletter distributed via bulk mailing list.",
    ))
    text = (
        f"EXCLUSIVE WEALTH DIGEST — UNLOCK 10X CRYPTO PROFITS THIS WEEK!\n"
        f"Newsletter Issue: {doc_no} | Date: {_format_date(e.issue_date, rng)}\n"
        f"Recipient: {e.email}\n"
        f"Why settle for ordinary savings returns when our automated algorithm multiplies capital?\n"
        f"Highlights inside this issue:\n{clauses}\n"
        f"Click http://crypto-alpha-vip.example.invalid to claim your free starter bonus."
    )
    return text, _base_metadata(e, doc_number=doc_no, issuing_org="Wealth Blast Media")


def _build_spam_edtech_promo(rng: random.Random, idx: int, e: FictionalEntity) -> tuple[str, dict]:
    doc_no = _synth_ref("SPAM", idx)
    text = (
        f"FLASH SALE: 90% OFF ALL CERTIFICATION BOOTCAMPS — LAST 2 HOURS ONLY!\n"
        f"Promo Batch: {doc_no} | Date: {_format_date(e.issue_date, rng)}\n"
        f"Become a millionaire AI architect in 14 days! Enroll now at a massive discount and get "
        f"100% job guarantee vouchers, bonus resume templates, and surprise gadgets.\n"
        f"Limited seats left! Click http://mega-bootcamp-sale.example.invalid or reply to {e.email}."
    )
    return text, _base_metadata(e, doc_number=doc_no, issuing_org="Promo Academy Mailer")


def _build_spam_retail_voucher(rng: random.Random, idx: int, e: FictionalEntity) -> tuple[str, dict]:
    doc_no = _synth_ref("SPAM", idx)
    text = (
        f"FESTIVE MEGA CLEARANCE COUPON — FLAT 85% OFF ELECTRONICS & APPLIANCES!\n"
        f"Voucher Code: {doc_no} | Valid On: {_format_date(e.issue_date, rng)}\n"
        f"Dear Shopper, unlock surprise mystery gift boxes and zero-cost coupon bundles! "
        f"Forward this promotional flyer to 5 friends and register at "
        f"http://mega-deals-coupons.example.invalid to claim your free smartphone voucher today!"
    )
    return text, _base_metadata(e, doc_number=doc_no, issuing_org="Retail Deals Network")


# =============================================================================
# REGISTRY: 40 TEMPLATE FAMILIES (4 train / 2 val / 2 test per category)
# =============================================================================

def _spec(template_id: str, category: str, split_group: str, builder) -> TemplateSpec:
    return TemplateSpec(
        template_id=template_id,
        category=category,
        label_id=CATEGORY_TO_ID[category],
        split_group=split_group,
        builder=builder,
    )


TEMPLATE_REGISTRY: tuple[TemplateSpec, ...] = (
    # Identity & KYC
    _spec("kyc_national_id_card", "Identity & KYC", "train", _build_kyc_national_id),
    _spec("kyc_tax_pan_card", "Identity & KYC", "train", _build_kyc_tax_pan),
    _spec("kyc_passport_bio", "Identity & KYC", "train", _build_kyc_passport_bio),
    _spec("kyc_driving_license", "Identity & KYC", "train", _build_kyc_driving_license),
    _spec("kyc_bank_update_form", "Identity & KYC", "val", _build_kyc_bank_update_form),
    _spec("kyc_telecom_caf", "Identity & KYC", "val", _build_kyc_telecom_caf),
    _spec("kyc_voter_roll_extract", "Identity & KYC", "test", _build_kyc_voter_roll),
    _spec("kyc_address_affidavit", "Identity & KYC", "test", _build_kyc_address_affidavit),
    # Banking & Finance
    _spec("fin_savings_statement", "Banking & Finance", "train", _build_fin_savings_statement),
    _spec("fin_loan_sanction", "Banking & Finance", "train", _build_fin_loan_sanction),
    _spec("fin_neft_advice", "Banking & Finance", "train", _build_fin_neft_advice),
    _spec("fin_fd_receipt", "Banking & Finance", "train", _build_fin_fd_receipt),
    _spec("fin_credit_card_bill", "Banking & Finance", "val", _build_fin_credit_card_bill),
    _spec("fin_tds_summary", "Banking & Finance", "val", _build_fin_tds_summary),
    _spec("fin_emi_schedule", "Banking & Finance", "test", _build_fin_emi_schedule),
    _spec("fin_cheque_return_memo", "Banking & Finance", "test", _build_fin_cheque_memo),
    # Land & Legal / Property
    _spec("prop_rental_agreement", "Land & Legal / Property", "train", _build_prop_rental_agreement),
    _spec("prop_sale_deed_abstract", "Land & Legal / Property", "train", _build_prop_sale_deed),
    _spec("prop_tax_receipt", "Land & Legal / Property", "train", _build_prop_tax_receipt),
    _spec("prop_land_survey_patta", "Land & Legal / Property", "train", _build_prop_survey_patta),
    _spec("prop_noc_certificate", "Land & Legal / Property", "val", _build_prop_noc),
    _spec("prop_possession_letter", "Land & Legal / Property", "val", _build_prop_possession),
    _spec("prop_lease_renewal_addendum", "Land & Legal / Property", "test", _build_prop_lease_renewal),
    _spec("prop_encumbrance_extract", "Land & Legal / Property", "test", _build_prop_encumbrance),
    # Personal Documents
    _spec("pers_university_marksheet", "Personal Documents", "train", _build_pers_marksheet),
    _spec("pers_degree_provisional", "Personal Documents", "train", _build_pers_degree),
    _spec("pers_medical_discharge", "Personal Documents", "train", _build_pers_medical),
    _spec("pers_insurance_policy", "Personal Documents", "train", _build_pers_insurance),
    _spec("pers_travel_itinerary", "Personal Documents", "val", _build_pers_travel),
    _spec("pers_offer_letter", "Personal Documents", "val", _build_pers_offer_letter),
    _spec("pers_fictional_resume", "Personal Documents", "test", _build_pers_resume),
    _spec("pers_bonafide_letter", "Personal Documents", "test", _build_pers_bonafide),
    # Spam / Junk
    _spec("spam_kyc_phishing", "Spam / Junk", "train", _build_spam_kyc_phishing),
    _spec("spam_fake_loan_approval", "Spam / Junk", "train", _build_spam_fake_loan),
    _spec("spam_plot_investment_flyer", "Spam / Junk", "train", _build_spam_plot_flyer),
    _spec("spam_lottery_prize", "Spam / Junk", "train", _build_spam_lottery),
    _spec("spam_credit_limit_scam", "Spam / Junk", "val", _build_spam_card_upgrade),
    _spec("spam_crypto_newsletter", "Spam / Junk", "val", _build_spam_crypto_newsletter),
    _spec("spam_edtech_promo", "Spam / Junk", "test", _build_spam_edtech_promo),
    _spec("spam_retail_voucher", "Spam / Junk", "test", _build_spam_retail_voucher),
)
