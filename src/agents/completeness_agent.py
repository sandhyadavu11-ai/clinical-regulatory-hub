"""
completeness_agent.py
TMF Completeness Agent.

Design decision (important to explain in interviews): whether a required document
is MISSING or EXPIRED is a deterministic fact - it must never depend on an LLM's
interpretation, because a hallucinated "looks fine" on a compliance check is
unacceptable. So this agent computes gaps with plain Python logic against the
TMF Reference Model. The LLM's role is limited to translating the structured
findings into a clear, prioritized narrative a human can act on quickly -
it never decides compliance status itself.
"""

import json
from datetime import datetime, date
from pathlib import Path

DATA_DIR = Path(__file__).parent.parent.parent / "data"


def load_reference_model():
    with open(DATA_DIR / "tmf_reference_model.json", encoding="utf-8") as f:
        return json.load(f)


def _parse_date(value):
    if not value:
        return None
    try:
        return datetime.strptime(value, "%Y-%m-%d").date()
    except ValueError:
        return None


def check_completeness(documents: list[dict], site: str, as_of: date = None) -> dict:
    """
    Compare the documents actually on file (from the database) against every
    required artifact in the TMF Reference Model for a given site.

    Returns a structured report: missing required docs, expired docs, and
    docs that are fine. This is the deterministic core - no AI involved.
    """
    as_of = as_of or date.today()
    model = load_reference_model()
    site_docs = {d["artifact_id"]: d for d in documents if d["site"] == site}

    missing = []
    expired = []
    ok = []

    for zone in model["zones"]:
        for artifact in zone["artifacts"]:
            aid = artifact["artifact_id"]
            record = site_docs.get(aid)

            if not artifact["required"]:
                continue

            if record is None or record["status"] == "Missing" or not record.get("filename"):
                missing.append({
                    "artifact_id": aid,
                    "artifact_name": artifact["name"],
                    "zone": zone["zone_name"],
                })
                continue

            exp = _parse_date(record.get("expiration_date"))
            if exp and exp < as_of:
                expired.append({
                    "artifact_id": aid,
                    "artifact_name": artifact["name"],
                    "zone": zone["zone_name"],
                    "expiration_date": record["expiration_date"],
                    "days_overdue": (as_of - exp).days,
                })
                continue

            ok.append({"artifact_id": aid, "artifact_name": artifact["name"]})

    return {
        "site": site,
        "as_of": as_of.isoformat(),
        "missing": missing,
        "expired": expired,
        "ok_count": len(ok),
        "total_required": len(missing) + len(expired) + len(ok),
    }


def build_narrative_prompt(report: dict) -> str:
    """Builds the prompt we'd send to Claude to turn the structured report into
    a prioritized, human-readable summary. Kept separate from the API call so
    it can be unit-tested and reviewed without needing API access."""
    return f"""You are a clinical trial regulatory coordinator's assistant. You have
been given a STRUCTURED, PRE-COMPUTED compliance report for {report['site']} as of
{report['as_of']}. Do not re-evaluate compliance status yourself - the missing/expired
determinations below are already final facts. Your only job is to write a short,
prioritized action summary (5 sentences max) for a Clinical Research Regulatory
Specialist, ordering issues by regulatory risk (expired approvals first, then
missing required documents), in plain professional language.

STRUCTURED FINDINGS:
Missing required documents: {json.dumps(report['missing'], indent=2)}
Expired documents: {json.dumps(report['expired'], indent=2)}
Documents on file and current: {report['ok_count']} of {report['total_required']} required artifacts.
"""
