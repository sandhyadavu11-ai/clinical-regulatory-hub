"""
regulatory_intel_agent.py
Regulatory Intelligence Agent.

The real-world problem: FDA guidance documents and ICH guidelines update
periodically, and someone has to figure out "does this actually change what
our SOPs require us to do?" This agent takes pasted guidance text (in a
production deployment, this would be fetched via a live web search / RSS
feed of FDA/ICH updates) plus a short description of your current SOP, and
produces a plain-language impact assessment.

Kept intentionally simple: this is the agent most clearly suited to a v2
"live web search" upgrade, which is called out in the README as a next step
rather than faked here.
"""

import os
from anthropic import Anthropic

SYSTEM_PROMPT = """You are assisting a Clinical Research Regulatory Specialist in
triaging new regulatory guidance. Given the text of a new or updated guidance
document, and a short description of the organization's current relevant SOP,
produce a brief impact assessment.

Rules:
- Be conservative: if the guidance doesn't clearly require an SOP change, say so
  plainly rather than manufacturing urgency.
- Structure your answer as: (1) one-sentence plain-language summary of what
  changed in the guidance, (2) whether it appears to affect the described SOP
  (Yes / No / Possibly, with reasoning), (3) a recommended next action if any.
- Keep the entire response under 150 words. This is a triage tool, not a full
  regulatory analysis - it flags things for human follow-up.
"""


def run_impact_check(guidance_text: str, current_sop_summary: str, api_key: str = None) -> str:
    key = api_key or os.environ.get("ANTHROPIC_API_KEY")
    if not key:
        raise RuntimeError(
            "No Anthropic API key found. Set the ANTHROPIC_API_KEY environment "
            "variable, or pass api_key= explicitly."
        )

    client = Anthropic(api_key=key)
    response = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=400,
        system=SYSTEM_PROMPT,
        messages=[{
            "role": "user",
            "content": f"NEW GUIDANCE TEXT:\n{guidance_text}\n\nCURRENT SOP SUMMARY:\n{current_sop_summary}",
        }],
    )
    return "".join(block.text for block in response.content if block.type == "text")
