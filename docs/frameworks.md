# Regulatory Frameworks Modeled in This Project

This project doesn't just manage generic documents - it's structured around the
same frameworks a Clinical Research Regulatory Specialist works against daily.
This page exists so a reviewer (or interviewer) can see the reasoning, not just
the code.

## 1. DIA TMF Reference Model

The [DIA TMF Reference Model](https://tmfrefmodel.com/) is the industry-standard
taxonomy for organizing a Trial Master File - the complete set of documents that
demonstrate a trial was conducted in compliance with GCP and applicable
regulations. Sponsors, CROs, and auditors index their TMFs against this model
(or a close variant of it) so that any auditor, from any organization, can
locate a given document type by its Zone and Artifact number.

`data/tmf_reference_model.json` in this project is a **simplified** version of
the real model (6 zones instead of the full ~11, with representative artifacts
in each) - simplified for a portfolio project, but structurally accurate:
Zone > Artifact, each artifact flagged as required or optional, and each
mapped to real regulatory purpose (e.g., IRB approvals, delegation logs,
investigator qualifications).

The `completeness_agent.py` module checks a site's actual documents against
this index and reports **missing** and **expired** required artifacts - this
is the core function of TMF quality control in real trial operations.

## 2. ICH-GCP E6(R2) - Informed Consent

ICH E6(R2) (the current international Good Clinical Practice guideline)
requires that informed consent be based on complete, current information about
the trial - meaning when a protocol amendment changes procedures or the risk
profile, the ICF must be updated and IRB-approved before those changes take
effect for new or continuing participants.

This project's centerpiece agent (`consistency_agent.py`) is built directly
around this requirement: it compares a protocol amendment against the current
ICF and flags every place informed consent would now be based on stale
information, then drafts specific plain-language replacement text.

## 3. 21 CFR Part 11 - Electronic Records and Audit Trails

FDA's 21 CFR Part 11 governs electronic records and electronic signatures in
FDA-regulated environments, including requirements for **audit trails**:
a secure, computer-generated, time-stamped record of who did what and when,
that cannot be altered.

This project **does not claim to be Part 11 compliant** (true compliance
requires a validated system, access controls, and electronic signature
workflows well beyond a portfolio project's scope) - but it models the core
concept with an **append-only** `audit_log` table in `db.py`: every database
change and every AI agent run is logged with a timestamp and never edited or
deleted. This demonstrates understanding of *why* audit trails matter, which
is the point of including it here.

## 4. Why the AI agents are structured the way they are

A recurring theme across all four agents: **the AI drafts, it never decides.**
- The completeness check is pure deterministic Python logic against the TMF
  model - an LLM never determines whether a document is missing or expired.
- The consistency agent produces *suggested* redline language for human review,
  not auto-approved ICF text.
- The submission agent drafts a cover letter for a human to edit and sign.
- The regulatory intelligence agent flags things for human follow-up rather
  than making a final "no action needed" call.

This mirrors how AI tools are actually being adopted in regulated environments
right now: as drafting and triage assistants operating under human review, not
as autonomous decision-makers on compliance-critical outputs.
