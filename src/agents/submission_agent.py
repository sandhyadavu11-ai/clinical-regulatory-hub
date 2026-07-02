"""
submission_agent.py
Submission Assembler Agent.

The real-world problem: assembling an IRB submission package (e.g., for a
protocol amendment) involves retyping the same metadata - study number, PI
name, amendment number, summary of changes - into a cover letter, a checklist,
and a transmittal form, over and over. This agent drafts the cover letter and
checklist FROM the structured metadata and source documents you already have,
so a human edits and signs rather than starting from a blank page.
"""

import json
import os
from anthropic import Anthropic

SYSTEM_PROMPT = """You are assisting a Clinical Research Regulatory Specialist by
drafting an IRB/IEC submission cover letter and a submission checklist for a
protocol amendment package, based on the structured metadata and source text
provided.

Rules:
- Use a formal, professional regulatory tone appropriate for correspondence to
  an Institutional Review Board / Independent Ethics Committee.
- Do not invent facts (site names, dates, PI names) beyond what is provided -
  use clear placeholders like [PI NAME] or [SITE NUMBER] for anything missing.
- The checklist should list every document type that is standard for a protocol
  amendment IRB submission (amended protocol, amended ICF with tracked changes,
  summary of changes memo, updated Investigator's Brochure if applicable).
- Respond with ONLY valid JSON, no markdown, matching this schema:

{
  "cover_letter": "the full drafted cover letter text",
  "checklist": ["item 1", "item 2", "..."]
}
"""


def build_user_message(study_id: str, amendment_summary: str, metadata: dict) -> str:
    return f"""STUDY ID: {study_id}
SUMMARY OF AMENDMENT CHANGES:
{amendment_summary}

ADDITIONAL METADATA (JSON):
{json.dumps(metadata, indent=2)}

Draft the cover letter and checklist as described in your instructions."""


def run_submission_assembly(study_id: str, amendment_summary: str, metadata: dict, api_key: str = None) -> dict:
    key = api_key or os.environ.get("ANTHROPIC_API_KEY")
    if not key:
        raise RuntimeError(
            "No Anthropic API key found. Set the ANTHROPIC_API_KEY environment "
            "variable, or pass api_key= explicitly."
        )

    client = Anthropic(api_key=key)
    response = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=1500,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": build_user_message(study_id, amendment_summary, metadata)}],
    )

    text_out = "".join(block.text for block in response.content if block.type == "text")
    cleaned = text_out.strip()
    if cleaned.startswith("```"):
        cleaned = cleaned.strip("`")
        if cleaned.startswith("json"):
            cleaned = cleaned[4:]
    return json.loads(cleaned.strip())
