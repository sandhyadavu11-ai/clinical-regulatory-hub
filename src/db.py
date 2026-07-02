"""
db.py
Database layer for the Clinical Trial Regulatory Compliance & Documentation Hub.

Why SQLite: real TMFs are indexed, structured document sets, not loose folders.
Modeling this relationally mirrors how eTMF systems (Veeva Vault, Florence, etc.)
actually work - every document has metadata, a version, a status, and a history.

Why an audit_log table: 21 CFR Part 11 requires that regulated electronic records
have a traceable audit trail (who did what, when). We're not "compliant" with
Part 11 here (that requires validated systems, e-signatures, etc.) - but modeling
an append-only audit log demonstrates understanding of the requirement.
"""

import sqlite3
from datetime import datetime
from pathlib import Path

DB_PATH = Path(__file__).parent.parent / "data" / "regulatory_hub.db"

SCHEMA = """
CREATE TABLE IF NOT EXISTS documents (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    artifact_id TEXT NOT NULL,
    artifact_name TEXT NOT NULL,
    site TEXT NOT NULL,
    document_date TEXT,
    expiration_date TEXT,
    status TEXT NOT NULL,
    filename TEXT,
    imported_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS audit_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    event_time TEXT NOT NULL,
    actor TEXT NOT NULL,
    action TEXT NOT NULL,
    details TEXT
);

CREATE TABLE IF NOT EXISTS agent_runs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    run_time TEXT NOT NULL,
    agent_name TEXT NOT NULL,
    input_summary TEXT,
    output_summary TEXT
);
"""


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """Create tables if they don't already exist. Safe to run multiple times."""
    conn = get_connection()
    conn.executescript(SCHEMA)
    conn.commit()
    conn.close()
    log_event("system", "init_db", "Database schema initialized or verified.")


def log_event(actor: str, action: str, details: str = ""):
    """Append-only audit trail entry. We never update or delete audit rows -
    that append-only property is the whole point of an audit trail."""
    conn = get_connection()
    conn.execute(
        "INSERT INTO audit_log (event_time, actor, action, details) VALUES (?, ?, ?, ?)",
        (datetime.utcnow().isoformat(), actor, action, details),
    )
    conn.commit()
    conn.close()


def log_agent_run(agent_name: str, input_summary: str, output_summary: str):
    conn = get_connection()
    conn.execute(
        "INSERT INTO agent_runs (run_time, agent_name, input_summary, output_summary) VALUES (?, ?, ?, ?)",
        (datetime.utcnow().isoformat(), agent_name, input_summary, output_summary),
    )
    conn.commit()
    conn.close()
    log_event("agent", f"run:{agent_name}", input_summary[:200])


def import_document_log_csv(csv_path: str):
    """Load the site document tracking CSV into the documents table."""
    import csv

    conn = get_connection()
    with open(csv_path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        rows = list(reader)
        for row in rows:
            conn.execute(
                """INSERT INTO documents
                   (artifact_id, artifact_name, site, document_date, expiration_date, status, filename, imported_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    row["artifact_id"],
                    row["artifact_name"],
                    row["site"],
                    row["document_date"] or None,
                    row["expiration_date"] or None,
                    row["status"],
                    row["filename"] or None,
                    datetime.utcnow().isoformat(),
                ),
            )
    conn.commit()
    conn.close()
    log_event("system", "import_csv", f"Imported {len(rows)} document records from {csv_path}")
    return len(rows)


def get_all_documents():
    conn = get_connection()
    rows = conn.execute("SELECT * FROM documents ORDER BY artifact_id").fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_audit_log():
    conn = get_connection()
    rows = conn.execute("SELECT * FROM audit_log ORDER BY id DESC").fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_agent_runs():
    conn = get_connection()
    rows = conn.execute("SELECT * FROM agent_runs ORDER BY id DESC").fetchall()
    conn.close()
    return [dict(r) for r in rows]
