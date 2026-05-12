"""
Seed script: populates the database with a realistic internal controls library.
Run once after initializing the database:  python -m src.models.seed_data
"""

from datetime import datetime, timedelta
from src.models.database import SessionLocal, init_db, Control


CONTROLS = [
    # ── Capital & Liquidity ───────────────────────────────────────────────────
    {
        "control_id":   "CTR-001",
        "name":         "Capital Adequacy Monitoring",
        "description":  (
            "Continuous monitoring of Tier 1 and Tier 2 capital ratios against "
            "regulatory minimums (Basel III). Includes automated alerts when ratios "
            "approach thresholds. Quarterly stress testing against adverse scenarios."
        ),
        "category":     "Capital Adequacy",
        "owner":        "Treasury & Capital Management",
        "framework":    "Basel III",
        "last_reviewed": datetime.utcnow() - timedelta(days=45),
    },
    {
        "control_id":   "CTR-002",
        "name":         "Liquidity Coverage Ratio (LCR) Tracking",
        "description":  (
            "Daily calculation and reporting of the LCR. Ensures high-quality liquid "
            "assets (HQLA) exceed 30-day net cash outflows under stress conditions. "
            "Automated breach alerts sent to CFO."
        ),
        "category":     "Liquidity Risk",
        "owner":        "Treasury & Capital Management",
        "framework":    "Basel III / LCR Rule",
        "last_reviewed": datetime.utcnow() - timedelta(days=30),
    },
    {
        "control_id":   "CTR-003",
        "name":         "Net Stable Funding Ratio (NSFR) Compliance",
        "description":  (
            "Monthly calculation of NSFR to ensure stable funding profiles over a "
            "one-year horizon. Reports submitted to board risk committee. Identifies "
            "funding gaps and triggers remediation planning."
        ),
        "category":     "Liquidity Risk",
        "owner":        "Treasury & Capital Management",
        "framework":    "Basel III / NSFR Rule",
        "last_reviewed": datetime.utcnow() - timedelta(days=60),
    },

    # ── AML / BSA ────────────────────────────────────────────────────────────
    {
        "control_id":   "CTR-004",
        "name":         "Transaction Monitoring System (TMS)",
        "description":  (
            "Automated system monitoring all customer transactions for suspicious "
            "activity patterns (structuring, layering, rapid movement). Generates "
            "SARs and CTRs. Tuned quarterly using FinCEN guidance."
        ),
        "category":     "AML / BSA",
        "owner":        "Financial Crime Compliance",
        "framework":    "BSA / FinCEN",
        "last_reviewed": datetime.utcnow() - timedelta(days=20),
    },
    {
        "control_id":   "CTR-005",
        "name":         "Customer Due Diligence (CDD) & KYC Program",
        "description":  (
            "Risk-based customer onboarding with tiered due diligence (Standard, "
            "Enhanced, Simplified). Includes beneficial ownership collection per "
            "FinCEN CDD Rule. Periodic refresh for high-risk customers."
        ),
        "category":     "AML / BSA",
        "owner":        "Financial Crime Compliance",
        "framework":    "BSA / FinCEN CDD Rule",
        "last_reviewed": datetime.utcnow() - timedelta(days=15),
    },
    {
        "control_id":   "CTR-006",
        "name":         "OFAC Sanctions Screening",
        "description":  (
            "Real-time screening of all transactions and customer records against OFAC "
            "SDN list and other sanctions lists. Automated blocking of prohibited "
            "transactions. Daily list updates from OFAC API."
        ),
        "category":     "Sanctions",
        "owner":        "Financial Crime Compliance",
        "framework":    "OFAC / BSA",
        "last_reviewed": datetime.utcnow() - timedelta(days=10),
    },

    # ── Consumer Protection ───────────────────────────────────────────────────
    {
        "control_id":   "CTR-007",
        "name":         "Fair Lending Compliance Program",
        "description":  (
            "Statistical analysis of lending decisions to detect disparate treatment "
            "or disparate impact across protected classes. Monthly HMDA data validation. "
            "Annual fair lending exam preparation."
        ),
        "category":     "Consumer Protection",
        "owner":        "Consumer Compliance",
        "framework":    "ECOA / HMDA / Fair Housing Act",
        "last_reviewed": datetime.utcnow() - timedelta(days=90),
    },
    {
        "control_id":   "CTR-008",
        "name":         "UDAAP Risk Assessment & Monitoring",
        "description":  (
            "Ongoing assessment of products and practices for Unfair, Deceptive, or "
            "Abusive Acts or Practices (UDAAP). Complaint trending analysis. "
            "Pre-launch review of new products and marketing materials."
        ),
        "category":     "Consumer Protection",
        "owner":        "Consumer Compliance",
        "framework":    "Dodd-Frank / CFPB",
        "last_reviewed": datetime.utcnow() - timedelta(days=75),
    },
    {
        "control_id":   "CTR-009",
        "name":         "Truth in Lending (TILA) / Reg Z Compliance",
        "description":  (
            "Automated disclosure generation and validation for all consumer credit "
            "products. APR calculation verification. Rescission rights tracking. "
            "Annual Reg Z training for lending staff."
        ),
        "category":     "Consumer Protection",
        "owner":        "Consumer Compliance",
        "framework":    "TILA / Reg Z",
        "last_reviewed": datetime.utcnow() - timedelta(days=120),
    },

    # ── Market Risk / Trading ─────────────────────────────────────────────────
    {
        "control_id":   "CTR-010",
        "name":         "Market Risk VaR Reporting",
        "description":  (
            "Daily Value-at-Risk (VaR) calculation across all trading portfolios. "
            "Stressed VaR computed weekly. Breach reporting to risk committee. "
            "Back-testing performed monthly to validate model accuracy."
        ),
        "category":     "Market Risk",
        "owner":        "Market Risk Management",
        "framework":    "Basel III / FRTB",
        "last_reviewed": datetime.utcnow() - timedelta(days=25),
    },
    {
        "control_id":   "CTR-011",
        "name":         "Volcker Rule Compliance Monitoring",
        "description":  (
            "Monitoring of proprietary trading activities and covered fund investments "
            "against Volcker Rule limits. Daily CEO/CFO attestation metrics. "
            "Annual CEO attestation to regulators."
        ),
        "category":     "Market Risk",
        "owner":        "Market Risk Management",
        "framework":    "Dodd-Frank / Volcker Rule",
        "last_reviewed": datetime.utcnow() - timedelta(days=40),
    },

    # ── Operational Risk ──────────────────────────────────────────────────────
    {
        "control_id":   "CTR-012",
        "name":         "Operational Risk Loss Event Tracking",
        "description":  (
            "Capture and categorization of all operational risk loss events (internal "
            "fraud, external fraud, process failures). Basel III loss data submission. "
            "Root cause analysis for events above $10K threshold."
        ),
        "category":     "Operational Risk",
        "owner":        "Operational Risk Management",
        "framework":    "Basel III / RCSA",
        "last_reviewed": datetime.utcnow() - timedelta(days=50),
    },
    {
        "control_id":   "CTR-013",
        "name":         "Third-Party Risk Management (TPRM)",
        "description":  (
            "Due diligence and ongoing monitoring of all critical third-party vendors. "
            "Annual risk assessments, contractual compliance reviews. Concentration risk "
            "analysis. Aligned with OCC guidance on third-party relationships."
        ),
        "category":     "Operational Risk",
        "owner":        "Third-Party Risk",
        "framework":    "OCC / Fed / FDIC TPRM Guidance",
        "last_reviewed": datetime.utcnow() - timedelta(days=80),
    },

    # ── Data & Reporting ──────────────────────────────────────────────────────
    {
        "control_id":   "CTR-014",
        "name":         "Regulatory Reporting (Call Report / FR Y-9C)",
        "description":  (
            "Quarterly preparation and filing of FFIEC Call Reports and Federal Reserve "
            "FR Y-9C. Automated data validation checks. SOX-style certification by "
            "CFO and Chief Accounting Officer."
        ),
        "category":     "Regulatory Reporting",
        "owner":        "Finance & Regulatory Reporting",
        "framework":    "FFIEC / Federal Reserve",
        "last_reviewed": datetime.utcnow() - timedelta(days=35),
    },
    {
        "control_id":   "CTR-015",
        "name":         "Data Governance & Data Quality Framework",
        "description":  (
            "Enterprise data governance including data lineage tracking, quality rules, "
            "and stewardship assignments for all critical data elements. Supports "
            "BCBS 239 compliance for risk data aggregation and reporting."
        ),
        "category":     "Data Governance",
        "owner":        "Chief Data Office",
        "framework":    "BCBS 239",
        "last_reviewed": datetime.utcnow() - timedelta(days=100),
    },

    # ── Cybersecurity ────────────────────────────────────────────────────────
    {
        "control_id":   "CTR-016",
        "name":         "Cybersecurity Incident Response Plan",
        "description":  (
            "Documented and tested incident response procedures for cybersecurity events. "
            "Aligned with NIST CSF and NY DFS Part 500. Annual tabletop exercises. "
            "72-hour regulatory notification SLA tracked."
        ),
        "category":     "Cybersecurity",
        "owner":        "Information Security",
        "framework":    "NIST CSF / NY DFS Part 500 / FFIEC",
        "last_reviewed": datetime.utcnow() - timedelta(days=55),
    },
    {
        "control_id":   "CTR-017",
        "name":         "Access Control & Identity Management",
        "description":  (
            "Role-based access controls (RBAC) with quarterly access recertification. "
            "Privileged access management (PAM) with just-in-time provisioning. "
            "Multi-factor authentication enforced for all critical systems."
        ),
        "category":     "Cybersecurity",
        "owner":        "Information Security",
        "framework":    "NIST CSF / SOX / NY DFS",
        "last_reviewed": datetime.utcnow() - timedelta(days=30),
    },

    # ── Stress Testing ────────────────────────────────────────────────────────
    {
        "control_id":   "CTR-018",
        "name":         "DFAST / CCAR Stress Testing Program",
        "description":  (
            "Annual Dodd-Frank Act Stress Test (DFAST) and Comprehensive Capital "
            "Analysis and Review (CCAR) submissions. Multi-scenario capital projections. "
            "Board-level review and challenge process."
        ),
        "category":     "Stress Testing",
        "owner":        "Capital Stress Testing",
        "framework":    "Dodd-Frank / Federal Reserve",
        "last_reviewed": datetime.utcnow() - timedelta(days=180),
    },
    {
        "control_id":   "CTR-019",
        "name":         "Resolution & Recovery Planning (Living Will)",
        "description":  (
            "Annual resolution plan submission for G-SIBs and D-SIBs. Identifies "
            "critical operations, core business lines, and resolution strategy. "
            "Playbooks updated quarterly."
        ),
        "category":     "Resolution Planning",
        "owner":        "Enterprise Risk Management",
        "framework":    "Dodd-Frank Title I / FDIC",
        "last_reviewed": datetime.utcnow() - timedelta(days=200),
    },

    # ── Privacy & Data Protection ─────────────────────────────────────────────
    {
        "control_id":   "CTR-020",
        "name":         "GLBA Safeguards Rule Compliance",
        "description":  (
            "Information security program meeting the Gramm-Leach-Bliley Act Safeguards "
            "Rule requirements. Annual risk assessment, vendor oversight, employee "
            "training, and incident response aligned with FTC updated standards."
        ),
        "category":     "Privacy & Data Protection",
        "owner":        "Privacy & Data Protection Office",
        "framework":    "GLBA / FTC Safeguards Rule",
        "last_reviewed": datetime.utcnow() - timedelta(days=70),
    },
]


def seed_controls():
    """Insert controls if they don't already exist."""
    init_db()
    db = SessionLocal()
    try:
        existing_ids = {c.control_id for c in db.query(Control.control_id).all()}
        new_controls = [c for c in CONTROLS if c["control_id"] not in existing_ids]
        if not new_controls:
            print("Controls already seeded — nothing to do.")
            return
        for ctrl_data in new_controls:
            db.add(Control(**ctrl_data))
        db.commit()
        print(f"Seeded {len(new_controls)} controls successfully.")
    finally:
        db.close()


if __name__ == "__main__":
    seed_controls()