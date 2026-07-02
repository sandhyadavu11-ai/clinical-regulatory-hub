"""
consistency_agent.py
Protocol-to-ICF Consistency Agent.

The real-world problem: when a protocol is amended (new procedure, new risk,
new visit), the Informed Consent Form has to be updated to match - and IRB
submitted - before the change takes effect at sites. In practice this update
lags the protocol amendment constantly, and manually comparing a 20+ page
protocol against a 10+ page ICF line-by-line is slow and error-prone.

What this agent does: takes the FULL TEXT of a protocol amendment and the FULL
TEXT of the current ICF, and asks Claude to (1) identify every substantive
inconsistency - new/changed procedures, risks, or schedule items not reflected
in the ICF - and (2) draft specific replacement language for each one.

Important design choice: the agent is instructed to output STRUCTURED JSON,
not freeform prose. That makes the output usable by the dashboard (can be
rendered as a table) and auditable (can be logged verbatim to agent_runs).
This mirrors how you'd actually want this deployed in a regulated workflow -
a human reviews and approves every suggested redline before anything is
submitted to an IRB. The agent drafts; it never auto-submits.
"""

import json
import os
from anthropic import Anthropic

SYSTEM_PROMPT = """You are assisting a Clinical Research Regulatory Specialist by
comparing a clinical trial protocol amendment against the CURRENT informed consent
form (ICF) to find places where the ICF is now out of date.

Rules:
- Only flag SUBSTANTIVE inconsistencies: new or changed procedures, new or changed
  risks, new or changed visit schedule items, or anything a participant would need
  to know to give truly informed consent.
- Ignore purely stylistic differences in wording that don't change meaning.
- For each inconsistency, draft SPECIFIC replacement or additive language for the
  ICF, written in plain, participant-facing language (roughly 8th-grade reading
  level, consistent with ICH-GCP E6(R2) informed consent expectations).
- You are drafting SUGGESTIONS for human review. You are not making a final
  determination and you are not submitting anything.
- Respond with ONLY valid JSON, no markdown formatting, no commentary outside
  the JSON, matching exactly this schema:

{
  "inconsistencies": [
    {
      "topic": "short label, e.g. 'New ECG procedure'",
      "protocol_source": "the specific new/changed protocol text this is based on",
      "current_icf_gap": "what the ICF currently says or fails to say",
      "suggested_icf_language": "the specific drafted replacement/additive language for the ICF",
      "risk_level": "high | medium | low"
    }
  ],
  "summary": "one or two sentence plain-language summary of the overall review for a regulatory specialist"
}
"""


def build_user_message(protocol_amendment_text: str, current_icf_text: str) -> str:
    return f"""PROTOCOL AMENDMENT (full text):
---
{protocol_amendment_text}
---

CURRENT ICF (full text):
---
{current_icf_text}
---

Compare these and return the JSON described in your instructions."""


def run_consistency_check(protocol_amendment_text: str, current_icf_text: str, api_key: str = None) -> dict:
    """
    Calls the Claude API to perform the comparison. Requires an Anthropic API
    key - pass one in directly, or set the ANTHROPIC_API_KEY environment
    variable. Returns the parsed JSON result as a Python dict.
    """
    key = api_key or os.environ.get("ANTHROPIC_API_KEY")
    if not key:
        raise RuntimeError(
            "No Anthropic API key found. Set the ANTHROPIC_API_KEY environment "
            "variable, or pass api_key= explicitly."
        )

    client = Anthropic(api_key=key)
    response = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=2000,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": build_user_message(protocol_amendment_text, current_icf_text)}],
    )

    text_out = "".join(block.text for block in response.content if block.type == "text")

    # Defensive parsing: strip accidental markdown code fences if the model adds them
    cleaned = text_out.strip()
    if cleaned.startswith("```"):
        cleaned = cleaned.strip("`")
        if cleaned.startswith("json"):
            cleaned = cleaned[4:]
    return json.loads(cleaned.strip())
