"""
app.py
Clinical Trial Regulatory Compliance & Documentation Hub - main dashboard.

Run with: streamlit run app.py
Requires an Anthropic API key to use the AI agent tabs - enter it in the
sidebar. The key is kept only in memory for this session; it is never
written to disk or logged.

IMPORTANT: All data in this project is 100% SYNTHETIC. No real patient,
subject, or trial data is used anywhere in this repository.
"""

import sys
from pathlib import Path
from datetime import date

import streamlit as st

sys.path.insert(0, str(Path(__file__).parent / "src"))

import db  # noqa: E402
from agents import completeness_agent, consistency_agent, submission_agent, regulatory_intel_agent  # noqa: E402

DATA_DIR = Path(__file__).parent / "data"

st.set_page_config(page_title="Clinical Regulatory Hub", layout="wide")

# --- Setup: ensure DB exists and is loaded with the sample data ---
db.init_db()
if not db.get_all_documents():
    db.import_document_log_csv(str(DATA_DIR / "site04_document_log.csv"))

st.title("Clinical Trial Regulatory Compliance & Documentation Hub")
st.caption(
    "Portfolio project | All trial, site, and document data is synthetic. "
    "Built around the DIA TMF Reference Model, ICH-GCP E6(R2), and 21 CFR Part 11 concepts."
)

with st.sidebar:
    st.header("Settings")
    api_key = st.text_input("Anthropic API key", type="password", help="Only kept in memory for this session.")
    st.markdown("---")
    st.markdown(
        "**About this project**\n\n"
        "A synthetic Trial Master File (TMF) tracking system with four AI agents "
        "that reduce regulatory documentation cycle time. See the README and "
        "`/docs` folder for the full write-up."
    )

tab1, tab2, tab3, tab4 = st.tabs([
    "TMF Completeness",
    "Protocol \u2192 ICF Consistency",
    "Submission Assembler",
    "Regulatory Intelligence",
])

# ---------------- TAB 1: TMF Completeness Agent ----------------
with tab1:
    st.subheader("TMF Completeness Agent")
    st.write(
        "Deterministic gap analysis against the TMF Reference Model, with an "
        "optional AI-generated action summary layered on top."
    )

    documents = db.get_all_documents()
    sites = sorted(set(d["site"] for d in documents))
    site = st.selectbox("Site", sites)

    report = completeness_agent.check_completeness(documents, site, as_of=date.today())

    col1, col2, col3 = st.columns(3)
    col1.metric("Required artifacts on file & current", f"{report['ok_count']} / {report['total_required']}")
    col2.metric("Missing", len(report["missing"]))
    col3.metric("Expired", len(report["expired"]))

    if report["expired"]:
        st.error("Expired documents (highest priority)")
        st.table(report["expired"])
    if report["missing"]:
        st.warning("Missing required documents")
        st.table(report["missing"])
    if not report["expired"] and not report["missing"]:
        st.success("All required TMF artifacts are on file and current for this site.")

    if st.button("Generate AI action summary", key="btn_completeness"):
        if not api_key:
            st.info("Enter your Anthropic API key in the sidebar to use this feature.")
        else:
            with st.spinner("Asking Claude to draft a prioritized summary..."):
                try:
                    from anthropic import Anthropic
                    client = Anthropic(api_key=api_key)
                    prompt = completeness_agent.build_narrative_prompt(report)
                    resp = client.messages.create(
                        model="claude-sonnet-4-6",
                        max_tokens=300,
                        messages=[{"role": "user", "content": prompt}],
                    )
                    summary = "".join(b.text for b in resp.content if b.type == "text")
                    st.markdown(f"**AI Summary:**\n\n{summary}")
                    db.log_agent_run("completeness_agent", f"site={site}", summary[:300])
                except Exception as e:
                    st.error(f"Agent call failed: {e}")

    with st.expander("View raw document log"):
        st.table(documents)

# ---------------- TAB 2: Consistency Agent ----------------
with tab2:
    st.subheader("Protocol \u2192 ICF Consistency Agent")
    st.write(
        "Compares a protocol amendment against the current ICF and drafts specific "
        "redline language for every substantive gap. A human reviews and approves "
        "every suggestion before it goes anywhere near an IRB submission."
    )

    protocol_text = (DATA_DIR / "protocol_v2.0_amendment.txt").read_text(encoding="utf-8")
    icf_text = (DATA_DIR / "icf_v1.0_current.txt").read_text(encoding="utf-8")

    colA, colB = st.columns(2)
    with colA:
        st.markdown("**Protocol Amendment v2.0 (sample)**")
        st.text_area("protocol", protocol_text, height=300, label_visibility="collapsed")
    with colB:
        st.markdown("**Current ICF v1.0 (sample)**")
        st.text_area("icf", icf_text, height=300, label_visibility="collapsed")

    if st.button("Run consistency check", key="btn_consistency"):
        if not api_key:
            st.info("Enter your Anthropic API key in the sidebar to use this feature.")
        else:
            with st.spinner("Comparing protocol amendment against ICF..."):
                try:
                    result = consistency_agent.run_consistency_check(protocol_text, icf_text, api_key=api_key)
                    st.markdown(f"**Summary:** {result.get('summary', '')}")
                    for item in result.get("inconsistencies", []):
                        with st.container(border=True):
                            level = item.get("risk_level", "medium").upper()
                            st.markdown(f"**{item.get('topic')}**  \u2014  Risk: `{level}`")
                            st.caption(f"Protocol basis: {item.get('protocol_source')}")
                            st.caption(f"Current ICF gap: {item.get('current_icf_gap')}")
                            st.markdown(f"*Suggested ICF language:*\n\n> {item.get('suggested_icf_language')}")
                    db.log_agent_run(
                        "consistency_agent",
                        "protocol_v2.0 vs icf_v1.0",
                        result.get("summary", "")[:300],
                    )
                except Exception as e:
                    st.error(f"Agent call failed: {e}")

# ---------------- TAB 3: Submission Assembler ----------------
with tab3:
    st.subheader("Submission Assembler Agent")
    st.write("Drafts an IRB submission cover letter and checklist from structured metadata.")

    study_id = st.text_input("Study ID", value="SYNTH-001")
    amendment_summary = st.text_area(
        "Summary of amendment changes",
        value=(
            "Added a 12-lead ECG at Baseline and Week 8 visits; added dizziness and mild "
            "QT interval prolongation as known risks; added a 10 mL PK blood sample at Week 8."
        ),
        height=100,
    )
    pi_name = st.text_input("Principal Investigator name (optional)", value="")
    site_number = st.text_input("Site number (optional)", value="Site 04")

    if st.button("Draft submission package", key="btn_submission"):
        if not api_key:
            st.info("Enter your Anthropic API key in the sidebar to use this feature.")
        else:
            with st.spinner("Drafting cover letter and checklist..."):
                try:
                    metadata = {"pi_name": pi_name or "[PI NAME]", "site_number": site_number or "[SITE NUMBER]"}
                    result = submission_agent.run_submission_assembly(
                        study_id, amendment_summary, metadata, api_key=api_key
                    )
                    st.markdown("**Draft Cover Letter**")
                    st.text_area("cover_letter_out", result.get("cover_letter", ""), height=300, label_visibility="collapsed")
                    st.markdown("**Submission Checklist**")
                    for item in result.get("checklist", []):
                        st.checkbox(item, key=f"chk_{item}")
                    db.log_agent_run("submission_agent", f"study={study_id}", "cover letter + checklist drafted")
                except Exception as e:
                    st.error(f"Agent call failed: {e}")

# ---------------- TAB 4: Regulatory Intelligence ----------------
with tab4:
    st.subheader("Regulatory Intelligence Agent")
    st.write(
        "Paste new guidance text and describe your current SOP to get a quick impact triage. "
        "(A production version would pull guidance updates via live web search.)"
    )

    guidance_text = st.text_area(
        "New guidance text (paste excerpt)",
        placeholder="e.g., excerpt from an FDA guidance or ICH E6(R3) update...",
        height=150,
    )
    sop_summary = st.text_area(
        "Current SOP summary",
        placeholder="e.g., Our informed consent SOP requires IRB re-approval of ICF changes "
        "within 10 business days of a protocol amendment...",
        height=100,
    )

    if st.button("Run impact triage", key="btn_intel"):
        if not api_key:
            st.info("Enter your Anthropic API key in the sidebar to use this feature.")
        elif not guidance_text.strip() or not sop_summary.strip():
            st.info("Please fill in both fields.")
        else:
            with st.spinner("Assessing impact..."):
                try:
                    result = regulatory_intel_agent.run_impact_check(guidance_text, sop_summary, api_key=api_key)
                    st.markdown(result)
                    db.log_agent_run("regulatory_intel_agent", guidance_text[:100], result[:300])
                except Exception as e:
                    st.error(f"Agent call failed: {e}")

# ---------------- Audit trail viewer ----------------
st.markdown("---")
with st.expander("Audit Log (21 CFR Part 11 concept - append-only event history)"):
    st.table(db.get_audit_log())
