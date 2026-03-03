"""
Tax Notice Response System — Standalone Streamlit Application
Run: pip install streamlit pandas openpyxl PyPDF2 && streamlit run tax_notice_system.py
"""

import streamlit as st
import json
import os
from datetime import datetime, date
from typing import Optional

# ─── Page Config ───
st.set_page_config(
    page_title="Tax Notice Response System",
    page_icon="📋",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ─── Custom CSS ───
st.markdown("""
<style>
    .main-header { font-size: 2rem; font-weight: 700; color: #1a1a2e; margin-bottom: 0.5rem; }
    .sub-header { font-size: 1rem; color: #555; margin-bottom: 2rem; }
    .finding-card {
        background: #f8f9fc; border-left: 4px solid #4361ee;
        padding: 1rem 1.2rem; border-radius: 0 8px 8px 0; margin-bottom: 1rem;
    }
    .finding-card.accepted { border-left-color: #2ec4b6; }
    .finding-card.rejected { border-left-color: #e63946; }
    .finding-card.partial  { border-left-color: #f4a261; }
    .status-badge {
        display: inline-block; padding: 2px 10px; border-radius: 12px;
        font-size: 0.8rem; font-weight: 600; color: #fff;
    }
    .badge-green  { background: #2ec4b6; }
    .badge-red    { background: #e63946; }
    .badge-yellow { background: #f4a261; }
    .badge-blue   { background: #4361ee; }
    .metric-box {
        background: #fff; border: 1px solid #e0e0e0; border-radius: 10px;
        padding: 1.2rem; text-align: center;
    }
    .metric-value { font-size: 1.8rem; font-weight: 700; color: #1a1a2e; }
    .metric-label { font-size: 0.85rem; color: #888; }
</style>
""", unsafe_allow_html=True)

# ─── Session State Defaults ───
defaults = {
    "current_step": 0,
    "notice_data": None,
    "findings": [],
    "taxpayer_responses": {},
    "uploaded_docs": [],
    "case_references": [],
    "draft_response": None,
}
for k, v in defaults.items():
    if k not in st.session_state:
        st.session_state[k] = v

STEPS = [
    "📥 Notice Intake",
    "🔍 Data Extraction",
    "⚖️ Legal Analysis",
    "📝 Taxpayer Input",
    "📎 Documents",
    "📚 Case References",
    "📄 Draft Response",
]


# ═══════════════════════════════════════════
#  SIDEBAR
# ═══════════════════════════════════════════
with st.sidebar:
    st.image("https://img.icons8.com/color/96/tax.png", width=64)
    st.markdown("### Tax Notice Response System")
    st.markdown("---")
    for i, step in enumerate(STEPS):
        icon = "✅" if i < st.session_state.current_step else ("➡️" if i == st.session_state.current_step else "⬜")
        if st.button(f"{icon} {step}", key=f"nav_{i}", use_container_width=True):
            st.session_state.current_step = i
    st.markdown("---")
    st.caption("v1.0 · AI-Powered Tax Automation")


# ═══════════════════════════════════════════
#  HELPER: mock AI calls (replace with real LLM / RAG)
# ═══════════════════════════════════════════
def mock_extract_notice(text: str) -> dict:
    """Simulate AI extraction from notice text."""
    return {
        "sender": "Income Tax Department — CPC Bengaluru",
        "jurisdiction": "India — Income Tax Act, 1961",
        "notice_date": "2025-01-15",
        "notice_type": "Intimation u/s 143(1)",
        "assessment_year": "AY 2024-25",
        "pan": "ABCDE1234F",
        "summary": "Mismatch in income / TDS details leading to additional tax demand.",
        "total_demand": 245000.00,
        "findings": [
            {
                "id": 1,
                "observation": "Interest income of ₹1,20,000 from savings accounts not reported in ITR.",
                "section": "Section 56 — Income from Other Sources",
                "amount": 36000.00,
                "tax_impact": "Tax @ 30% on unreported interest income.",
            },
            {
                "id": 2,
                "observation": "TDS credit of ₹18,000 claimed but not reflected in Form 26AS.",
                "section": "Section 199 read with Rule 37BA",
                "amount": 18000.00,
                "tax_impact": "Disallowance of TDS credit.",
            },
            {
                "id": 3,
                "observation": "Deduction u/s 80C claimed at ₹2,00,000 exceeding the limit of ₹1,50,000.",
                "section": "Section 80C — Deduction Limit",
                "amount": 50000.00,
                "tax_impact": "Excess deduction of ₹50,000 added back to taxable income.",
            },
            {
                "id": 4,
                "observation": "Late filing fee u/s 234F not paid.",
                "section": "Section 234F",
                "amount": 5000.00,
                "tax_impact": "Levy of late filing fee.",
            },
        ],
    }


def mock_legal_analysis(finding: dict) -> dict:
    """Simulate RAG-based legal validation."""
    analyses = {
        1: {
            "validity": "Partially Valid",
            "reasoning": (
                "Section 56 mandates reporting of interest income. However, if interest "
                "is below ₹10,000 from a single bank, TDS is not deducted and taxpayers "
                "often omit it. The taxpayer should verify actual interest earned across "
                "all accounts via bank certificates."
            ),
            "risk_level": "Medium",
            "recommendation": "Obtain interest certificates from all banks. If total exceeds reported amount, file revised return.",
        },
        2: {
            "validity": "Questionable",
            "reasoning": (
                "Rule 37BA requires TDS credit to match Form 26AS. If the deductor has "
                "deposited TDS but filed incorrect returns, the taxpayer can request "
                "correction via the deductor or raise a grievance on TRACES."
            ),
            "risk_level": "Low",
            "recommendation": "Obtain TDS certificate (Form 16A) from deductor and cross-verify on TRACES.",
        },
        3: {
            "validity": "Valid",
            "reasoning": (
                "Section 80C clearly caps deduction at ₹1,50,000. Any claim beyond this "
                "limit is prima facie incorrect and will be disallowed."
            ),
            "risk_level": "High",
            "recommendation": "Accept the adjustment. Verify if the excess was a data entry error in the ITR.",
        },
        4: {
            "validity": "Valid",
            "reasoning": (
                "Section 234F prescribes a flat fee of ₹5,000 for returns filed after "
                "the due date (₹1,000 if income ≤ ₹5 lakh). This is a statutory levy."
            ),
            "risk_level": "High",
            "recommendation": "Accept unless the return was filed before the due date — provide acknowledgement as proof.",
        },
    }
    return analyses.get(finding["id"], {
        "validity": "Under Review",
        "reasoning": "Detailed analysis pending.",
        "risk_level": "Medium",
        "recommendation": "Provide additional documentation.",
    })


def mock_case_references(finding: dict) -> list:
    """Simulate 3rd-party court case lookup."""
    refs = {
        1: [
            {"case": "CIT v. Shoorji Vallabhdas (1962)", "court": "Supreme Court", "relevance": "Interest income must be on accrual basis, not receipt basis."},
            {"case": "DCIT v. Raghuvir Synthetics Ltd.", "court": "ITAT Ahmedabad", "relevance": "Interest on FDs assessable under 'Other Sources' even if linked to business."},
        ],
        2: [
            {"case": "Yashpal Sahni v. ACIT (2007)", "court": "ITAT Delhi", "relevance": "TDS credit cannot be denied to the assessee for deductor's default."},
            {"case": "Sumit Devendra Rajani v. ACIT", "court": "ITAT Mumbai", "relevance": "Credit of TDS must be allowed if deductor has deposited tax."},
        ],
        3: [
            {"case": "CBDT Circular No. 03/2020", "court": "CBDT", "relevance": "Clarification on aggregate limit under 80C, 80CCC, 80CCD(1)."},
        ],
        4: [
            {"case": "Brandbucket Media v. ITO (2023)", "court": "ITAT Hyderabad", "relevance": "Late fee u/s 234F not leviable if delay is attributable to technical glitch on portal."},
        ],
    }
    return refs.get(finding["id"], [])


def generate_draft_response(notice: dict, findings: list, responses: dict, cases: list) -> str:
    """Generate a structured draft reply."""
    today = date.today().strftime("%d %B %Y")
    lines = [
        f"**Date:** {today}\n",
        "**To:**",
        f"{notice['sender']}\n",
        f"**Subject:** Response to {notice['notice_type']} for {notice['assessment_year']}\n",
        f"**PAN:** {notice['pan']}\n",
        "---\n",
        "**Respected Sir/Madam,**\n",
        f"Reference is made to the {notice['notice_type']} dated {notice['notice_date']} "
        f"for {notice['assessment_year']}. The undersigned submits the following "
        "point-wise response to the observations raised therein:\n",
    ]
    for f in findings:
        fid = f["id"]
        resp = responses.get(fid, {})
        stance = resp.get("stance", "Under Review")
        remarks = resp.get("remarks", "")
        lines.append(f"### Finding {fid}: {f['observation'][:80]}…")
        lines.append(f"**Section Referenced:** {f['section']}")
        lines.append(f"**Demand Amount:** ₹{f['amount']:,.2f}")
        lines.append(f"**Taxpayer's Position:** {stance}\n")
        if remarks:
            lines.append(f"**Remarks:** {remarks}\n")
        # attach case refs
        finding_cases = [c for c in cases if c.get("finding_id") == fid]
        if finding_cases:
            lines.append("**Supporting Case Law:**")
            for c in finding_cases:
                lines.append(f"- *{c['case']}* ({c['court']}) — {c['relevance']}")
        lines.append("")
    lines += [
        "---\n",
        "The undersigned requests that the above submissions be considered and the "
        "demand be revised / dropped accordingly. Supporting documents are enclosed herewith.\n",
        "**Yours faithfully,**\n",
        "[Taxpayer Name]  \n[Address]  \n[Contact]",
    ]
    return "\n".join(lines)


# ═══════════════════════════════════════════
#  STEP 0 — NOTICE INTAKE
# ═══════════════════════════════════════════
def step_notice_intake():
    st.markdown('<p class="main-header">📥 Notice Intake</p>', unsafe_allow_html=True)
    st.markdown('<p class="sub-header">Upload or paste the tax notice to begin processing.</p>', unsafe_allow_html=True)

    tab_upload, tab_paste, tab_api = st.tabs(["📄 Upload PDF", "📝 Paste Text", "🔌 API / JSON"])

    with tab_upload:
        uploaded = st.file_uploader("Upload Notice (PDF / Image)", type=["pdf", "png", "jpg", "jpeg"])
        if uploaded:
            st.success(f"✅ Uploaded: {uploaded.name} ({uploaded.size / 1024:.1f} KB)")
            if st.button("🚀 Process Uploaded Notice", key="proc_upload"):
                with st.spinner("Extracting data with AI…"):
                    import time; time.sleep(1.5)
                    st.session_state.notice_data = mock_extract_notice("")
                    st.session_state.findings = st.session_state.notice_data["findings"]
                    st.session_state.current_step = 1
                    st.rerun()

    with tab_paste:
        text = st.text_area("Paste notice content here", height=250)
        if text and st.button("🚀 Process Text", key="proc_text"):
            with st.spinner("Extracting data with AI…"):
                import time; time.sleep(1.5)
                st.session_state.notice_data = mock_extract_notice(text)
                st.session_state.findings = st.session_state.notice_data["findings"]
                st.session_state.current_step = 1
                st.rerun()

    with tab_api:
        st.code(
            '{\n  "notice_id": "NTC-2025-001",\n  "source": "CPC-API",\n  "payload_base64": "...",\n  "format": "pdf"\n}',
            language="json",
        )
        api_json = st.text_area("Paste API JSON payload", height=150, key="api_json")
        if api_json and st.button("🚀 Process API Payload", key="proc_api"):
            with st.spinner("Processing API payload…"):
                import time; time.sleep(1)
                st.session_state.notice_data = mock_extract_notice(api_json)
                st.session_state.findings = st.session_state.notice_data["findings"]
                st.session_state.current_step = 1
                st.rerun()


# ═══════════════════════════════════════════
#  STEP 1 — DATA EXTRACTION REVIEW
# ═══════════════════════════════════════════
def step_data_extraction():
    st.markdown('<p class="main-header">🔍 Extracted Notice Data</p>', unsafe_allow_html=True)
    nd = st.session_state.notice_data

    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.markdown(f'<div class="metric-box"><div class="metric-label">Sender</div><div style="font-weight:600">{nd["sender"]}</div></div>', unsafe_allow_html=True)
    with col2:
        st.markdown(f'<div class="metric-box"><div class="metric-label">Jurisdiction</div><div style="font-weight:600">{nd["jurisdiction"]}</div></div>', unsafe_allow_html=True)
    with col3:
        st.markdown(f'<div class="metric-box"><div class="metric-label">Notice Date</div><div class="metric-value">{nd["notice_date"]}</div></div>', unsafe_allow_html=True)
    with col4:
        st.markdown(f'<div class="metric-box"><div class="metric-label">Total Demand</div><div class="metric-value" style="color:#e63946">₹{nd["total_demand"]:,.0f}</div></div>', unsafe_allow_html=True)

    st.markdown("#### 📋 Summary")
    st.info(nd["summary"])

    st.markdown("#### 📌 Identified Findings")
    for f in nd["findings"]:
        with st.expander(f"Finding {f['id']}: {f['observation'][:70]}…"):
            st.markdown(f"**Section:** {f['section']}")
            st.markdown(f"**Amount:** ₹{f['amount']:,.2f}")
            st.markdown(f"**Tax Impact:** {f['tax_impact']}")

    col_a, col_b = st.columns(2)
    with col_a:
        if st.button("⬅️ Back", key="back_1"):
            st.session_state.current_step = 0; st.rerun()
    with col_b:
        if st.button("Proceed to Legal Analysis ➡️", key="next_1", type="primary"):
            st.session_state.current_step = 2; st.rerun()


# ═══════════════════════════════════════════
#  STEP 2 — LEGAL / RAG ANALYSIS
# ═══════════════════════════════════════════
def step_legal_analysis():
    st.markdown('<p class="main-header">⚖️ AI Legal Analysis (RAG)</p>', unsafe_allow_html=True)
    st.markdown('<p class="sub-header">Each finding is validated against the relevant law using retrieval-augmented generation.</p>', unsafe_allow_html=True)

    if st.button("🤖 Run Legal Analysis on All Findings", type="primary"):
        progress = st.progress(0)
        for i, f in enumerate(st.session_state.findings):
            import time; time.sleep(0.8)
            f["analysis"] = mock_legal_analysis(f)
            progress.progress((i + 1) / len(st.session_state.findings))
        st.success("✅ Analysis complete for all findings.")
        st.rerun()

    for f in st.session_state.findings:
        analysis = f.get("analysis")
        if not analysis:
            continue
        risk_color = {"Low": "badge-green", "Medium": "badge-yellow", "High": "badge-red"}.get(analysis["risk_level"], "badge-blue")
        validity_color = {"Valid": "badge-red", "Partially Valid": "badge-yellow", "Questionable": "badge-green"}.get(analysis["validity"], "badge-blue")

        st.markdown(f"""
        <div class="finding-card">
            <strong>Finding {f['id']}:</strong> {f['observation'][:80]}…<br/>
            <span class="status-badge {validity_color}">{analysis['validity']}</span>
            <span class="status-badge {risk_color}">Risk: {analysis['risk_level']}</span>
        </div>
        """, unsafe_allow_html=True)

        with st.expander(f"📖 Detailed Analysis — Finding {f['id']}"):
            st.markdown(f"**Reasoning:** {analysis['reasoning']}")
            st.markdown(f"**Recommendation:** {analysis['recommendation']}")

    col_a, col_b = st.columns(2)
    with col_a:
        if st.button("⬅️ Back", key="back_2"):
            st.session_state.current_step = 1; st.rerun()
    with col_b:
        if st.button("Proceed to Taxpayer Input ➡️", key="next_2", type="primary"):
            st.session_state.current_step = 3; st.rerun()


# ═══════════════════════════════════════════
#  STEP 3 — TAXPAYER INPUT
# ═══════════════════════════════════════════
def step_taxpayer_input():
    st.markdown('<p class="main-header">📝 Taxpayer Response Input</p>', unsafe_allow_html=True)
    st.markdown('<p class="sub-header">Review each finding and provide your position — Accept, Reject, or Partially Accept.</p>', unsafe_allow_html=True)

    for f in st.session_state.findings:
        st.markdown(f"---\n#### Finding {f['id']}: {f['observation'][:80]}…")
        st.caption(f"Section: {f['section']} · Amount: ₹{f['amount']:,.2f}")

        stance = st.radio(
            "Your position",
            ["Accept", "Reject", "Partially Accept"],
            key=f"stance_{f['id']}",
            horizontal=True,
        )
        remarks = st.text_area("Remarks / Justification", key=f"remarks_{f['id']}", height=100)
        if stance == "Partially Accept":
            accepted_amt = st.number_input(
                "Accepted Amount (₹)", min_value=0.0, max_value=float(f["amount"]),
                value=float(f["amount"]) / 2, key=f"amt_{f['id']}"
            )
        else:
            accepted_amt = float(f["amount"]) if stance == "Accept" else 0.0

        st.session_state.taxpayer_responses[f["id"]] = {
            "stance": stance,
            "remarks": remarks,
            "accepted_amount": accepted_amt,
        }

    col_a, col_b = st.columns(2)
    with col_a:
        if st.button("⬅️ Back", key="back_3"):
            st.session_state.current_step = 2; st.rerun()
    with col_b:
        if st.button("Proceed to Documents ➡️", key="next_3", type="primary"):
            st.session_state.current_step = 4; st.rerun()


# ═══════════════════════════════════════════
#  STEP 4 — SUPPORTING DOCUMENTS
# ═══════════════════════════════════════════
def step_documents():
    st.markdown('<p class="main-header">📎 Supporting Documents</p>', unsafe_allow_html=True)
    st.markdown('<p class="sub-header">Upload any supporting evidence — bank statements, Form 16, computation sheets, etc.</p>', unsafe_allow_html=True)

    docs = st.file_uploader(
        "Upload documents",
        type=["pdf", "xlsx", "xls", "csv", "png", "jpg", "jpeg", "doc", "docx"],
        accept_multiple_files=True,
    )
    if docs:
        st.session_state.uploaded_docs = [d.name for d in docs]
        st.success(f"✅ {len(docs)} document(s) uploaded.")
        for d in docs:
            st.markdown(f"- 📄 **{d.name}** ({d.size / 1024:.1f} KB)")

    st.markdown("#### 🏷️ Tag Documents to Findings")
    for d_name in st.session_state.uploaded_docs:
        finding_ids = [f["id"] for f in st.session_state.findings]
        st.multiselect(f"Link **{d_name}** to findings:", finding_ids, key=f"tag_{d_name}")

    col_a, col_b = st.columns(2)
    with col_a:
        if st.button("⬅️ Back", key="back_4"):
            st.session_state.current_step = 3; st.rerun()
    with col_b:
        if st.button("Proceed to Case References ➡️", key="next_4", type="primary"):
            st.session_state.current_step = 5; st.rerun()


# ═══════════════════════════════════════════
#  STEP 5 — CASE REFERENCES
# ═══════════════════════════════════════════
def step_case_references():
    st.markdown('<p class="main-header">📚 Court / Tribunal Case References</p>', unsafe_allow_html=True)
    st.markdown('<p class="sub-header">Fetched from 3rd-party legal databases to strengthen your response.</p>', unsafe_allow_html=True)

    if st.button("🔎 Fetch Case References for All Findings", type="primary"):
        all_refs = []
        progress = st.progress(0)
        for i, f in enumerate(st.session_state.findings):
            import time; time.sleep(0.6)
            refs = mock_case_references(f)
            for r in refs:
                r["finding_id"] = f["id"]
            all_refs.extend(refs)
            progress.progress((i + 1) / len(st.session_state.findings))
        st.session_state.case_references = all_refs
        st.success(f"✅ Found {len(all_refs)} relevant case(s).")
        st.rerun()

    if st.session_state.case_references:
        for f in st.session_state.findings:
            refs = [r for r in st.session_state.case_references if r["finding_id"] == f["id"]]
            if refs:
                st.markdown(f"#### Finding {f['id']}")
                for r in refs:
                    st.markdown(f"""
                    <div class="finding-card">
                        <strong>{r['case']}</strong> — <em>{r['court']}</em><br/>
                        {r['relevance']}
                    </div>
                    """, unsafe_allow_html=True)

    st.markdown("#### 🔗 External Legal Database")
    st.markdown("[Open Indian Kanoon →](https://indiankanoon.org)  ·  [Open SCC Online →](https://www.scconline.com)")

    col_a, col_b = st.columns(2)
    with col_a:
        if st.button("⬅️ Back", key="back_5"):
            st.session_state.current_step = 4; st.rerun()
    with col_b:
        if st.button("Generate Draft Response ➡️", key="next_5", type="primary"):
            st.session_state.current_step = 6; st.rerun()


# ═══════════════════════════════════════════
#  STEP 6 — DRAFT RESPONSE
# ═══════════════════════════════════════════
def step_draft_response():
    st.markdown('<p class="main-header">📄 AI-Generated Draft Response</p>', unsafe_allow_html=True)

    if st.button("🤖 Generate Draft Response", type="primary"):
        with st.spinner("AI is drafting your response…"):
            import time; time.sleep(2)
            draft = generate_draft_response(
                st.session_state.notice_data,
                st.session_state.findings,
                st.session_state.taxpayer_responses,
                st.session_state.case_references,
            )
            st.session_state.draft_response = draft
            st.rerun()

    if st.session_state.draft_response:
        st.markdown("---")
        st.markdown(st.session_state.draft_response)
        st.markdown("---")

        edited = st.text_area(
            "✏️ Edit the draft below before downloading:",
            value=st.session_state.draft_response,
            height=400,
        )

        col1, col2 = st.columns(2)
        with col1:
            st.download_button(
                "⬇️ Download as Markdown",
                data=edited,
                file_name=f"tax_response_{datetime.now().strftime('%Y%m%d_%H%M')}.md",
                mime="text/markdown",
            )
        with col2:
            st.download_button(
                "⬇️ Download as Text",
                data=edited,
                file_name=f"tax_response_{datetime.now().strftime('%Y%m%d_%H%M')}.txt",
                mime="text/plain",
            )

    if st.button("⬅️ Back", key="back_6"):
        st.session_state.current_step = 5; st.rerun()

    st.markdown("---")
    if st.button("🔄 Start New Notice", type="secondary"):
        for k in defaults:
            st.session_state[k] = defaults[k]
        st.rerun()


# ═══════════════════════════════════════════
#  ROUTER
# ═══════════════════════════════════════════
step_map = {
    0: step_notice_intake,
    1: step_data_extraction,
    2: step_legal_analysis,
    3: step_taxpayer_input,
    4: step_documents,
    5: step_case_references,
    6: step_draft_response,
}
step_map[st.session_state.current_step]()
