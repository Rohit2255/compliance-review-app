import sqlite3
from datetime import datetime, timezone
from typing import Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.pii import store

router = APIRouter()


def _conn():
    conn = sqlite3.connect(store.DB_PATH)
    conn.execute(
        "CREATE TABLE IF NOT EXISTS decisions ("
        "document_id TEXT PRIMARY KEY, decision TEXT NOT NULL, "
        "note TEXT NOT NULL, decided_at TEXT NOT NULL)"
    )
    return conn


class DecisionBody(BaseModel):
    decision: Literal["APPROVED", "REJECTED"]
    note: str = Field(default="", max_length=2000)


@router.post("/documents/{document_id}/decision")
def record_decision(document_id: str, body: DecisionBody):
    """Only a human officer calls this. The AI analysis path never touches it."""
    try:
        store.load_document(document_id)
    except KeyError:
        raise HTTPException(404, "Document not found")
    decided_at = datetime.now(timezone.utc).isoformat()
    with _conn() as conn:
        conn.execute("INSERT OR REPLACE INTO decisions VALUES (?, ?, ?, ?)",
                     (document_id, body.decision, body.note, decided_at))
    return {"document_id": document_id, "decision": body.decision,
            "note": body.note, "decided_at": decided_at}


@router.get("/documents/{document_id}/decision")
def get_decision(document_id: str):
    try:
        store.load_document(document_id)
    except KeyError:
        raise HTTPException(404, "Document not found")
    with _conn() as conn:
        row = conn.execute(
            "SELECT decision, note, decided_at FROM decisions WHERE document_id = ?",
            (document_id,)).fetchone()
    if row is None:
        return {"document_id": document_id, "decision": "PENDING"}
    return {"document_id": document_id, "decision": row[0],
            "note": row[1], "decided_at": row[2]}