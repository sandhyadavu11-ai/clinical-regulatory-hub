![TMF Completeness dashboard showing gap analysis results](docs/dashboard_screenshot.png)

# Clinical Trial Regulatory Compliance & Documentation Hub

A portfolio project simulating the core day-to-day work of a Clinical Research
Regulatory Specialist: managing a Trial Master File (TMF), tracking IRB/ethics
approvals, keeping informed consent forms in sync with protocol amendments, and
assembling IRB submission packages - with four AI agents built in to reduce the
manual documentation cycle.

> **All trial, site, and participant data in this repository is 100% synthetic.**
> No real patient, subject, or PHI/PII data is used anywhere. See
> [`docs/frameworks.md`](docs/frameworks.md) for the regulatory frameworks this
> project is built around.

## The problem this models

Clinical trial regulatory documentation is high-volume and detail-critical:
protocol amendments require corresponding ICF updates before they can go live,
Trial Master Files need continuous completeness checks against a reference
model, and IRB submission packages require the same metadata retyped across
multiple documents. This project builds a small but structurally accurate
system for managing that, plus AI agents targeted at the specific bottlenecks.

## What's inside

| Component | What it does |
|---|---|
| `data/tmf_reference_model.json` | Simplified index based on the real DIA TMF Reference Model (zones, artifacts, required flags) |
| `src/db.py` | SQLite layer: document tracking + an append-only audit log (21 CFR Part 11 concept) |
| `src/agents/completeness_agent.py` | **TMF Completeness Agent** - deterministic gap/expiration check against the reference model, with an optional AI narrative summary |
| `src/agents/consistency_agent.py` | **Protocol \u2192 ICF Consistency Agent** - compares a protocol amendment to the current ICF and drafts specific redline language for every gap |
| `src/agents/submission_agent.py` | **Submission Assembler Agent** - drafts an IRB submission cover letter and checklist from structured metadata |
| `src/agents/regulatory_intel_agent.py` | **Regulatory Intelligence Agent** - triages whether new guidance text affects a described SOP |
| `app.py` | Streamlit dashboard tying it all together |

## Why AI agents, specifically here

A recurring design decision across this project: **the AI drafts, it never
decides.** Whether a document is missing or expired is computed with plain
deterministic Python against the TMF Reference Model - never left to an LLM's
judgment. The agents are used where they're actually good: turning structured
findings into readable summaries, comparing long text for inconsistencies, and
drafting first-pass documents for human review. See `docs/frameworks.md` for
the full reasoning.

**Where this saves real time:** manually comparing a protocol amendment against
an ICF line-by-line commonly takes 30-45 minutes for a moderate-length consent
form. The consistency agent produces a structured first-pass redline draft in
well under a minute - a human still reviews and approves every suggestion, but
starts from a draft instead of a blank comparison.

## Running it locally

```bash
git clone https://github.com/YOUR-USERNAME/clinical-regulatory-hub.git
cd clinical-regulatory-hub
python -m venv venv
venv\Scripts\activate        # Windows
pip install -r requirements.txt
streamlit run app.py
```

You'll need an [Anthropic API key](https://console.anthropic.com/) to use the
AI agent features - enter it in the app's sidebar (kept in memory only, never
written to disk).

## Project structure

```
clinical-regulatory-hub/
├── app.py                          # Streamlit dashboard
├── requirements.txt
├── data/
│   ├── tmf_reference_model.json    # Simplified DIA TMF Reference Model
│   ├── protocol_v1.0.txt           # Synthetic original protocol
│   ├── protocol_v2.0_amendment.txt # Synthetic amendment (new risk/procedure)
│   ├── icf_v1.0_current.txt        # Synthetic ICF, not yet updated for the amendment
│   └── site04_document_log.csv     # Synthetic document tracking log with intentional gaps
├── src/
│   ├── db.py                       # SQLite + audit trail
│   └── agents/
│       ├── completeness_agent.py
│       ├── consistency_agent.py
│       ├── submission_agent.py
│       └── regulatory_intel_agent.py
└── docs/
    └── frameworks.md               # Write-up of DIA TMF Model, ICH-GCP E6(R2), 21 CFR Part 11
```

## Roadmap / possible next steps

- Wire the Regulatory Intelligence Agent to a live web search of FDA/ICH
  guidance updates instead of pasted text
- Add a second synthetic site to demonstrate cross-site TMF comparison
- Add PDF metadata extraction so uploaded documents auto-populate the tracking log

