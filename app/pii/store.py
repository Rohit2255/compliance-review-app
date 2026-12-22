import json
import sqlite3

DB_PATH = "compliance.db"


def _conn():
    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        "CREATE TABLE IF NOT EXISTS pii_mappings ("
        "document_id TEXT PRIMARY KEY, mapping_json TEXT NOT NULL)"
    )
    conn.execute(
        "CREATE TABLE IF NOT EXISTS documents ("
        "document_id TEXT PRIMARY KEY, masked_text TEXT NOT NULL)"
    )
    conn.execute(
        "CREATE TABLE IF NOT EXISTS analysis_cache ("
        "document_id TEXT, prompt_version TEXT, model_id TEXT, result_json TEXT NOT NULL, "
        "PRIMARY KEY (document_id, prompt_version, model_id))"
    )
    return conn


def save_mapping(document_id: str, mapping: dict) -> None:
    with _conn() as conn:
        conn.execute(
            "INSERT OR REPLACE INTO pii_mappings VALUES (?, ?)",
            (document_id, json.dumps(mapping)),
        )


def load_mapping(document_id: str) -> dict:
    with _conn() as conn:
        row = conn.execute(
            "SELECT mapping_json FROM pii_mappings WHERE document_id = ?",
            (document_id,),
        ).fetchone()
    if row is None:
        raise KeyError(f"No mapping for document {document_id}")
    return json.loads(row[0])


def save_document(document_id: str, masked_text: str) -> None:
    with _conn() as conn:
        conn.execute(
            "INSERT OR REPLACE INTO documents VALUES (?, ?)",
            (document_id, masked_text),
        )


def load_document(document_id: str) -> str:
    with _conn() as conn:
        row = conn.execute(
            "SELECT masked_text FROM documents WHERE document_id = ?",
            (document_id,),
        ).fetchone()
    if row is None:
        raise KeyError(f"No document {document_id}")
    return row[0]


def save_cached_analysis(document_id: str, prompt_version: str, model_id: str, result: dict):
    with _conn() as conn:
        conn.execute(
            "INSERT OR REPLACE INTO analysis_cache VALUES (?, ?, ?, ?)",
            (document_id, prompt_version, model_id, json.dumps(result)),
        )


def load_cached_analysis(document_id: str, prompt_version: str, model_id: str):
    with _conn() as conn:
        row = conn.execute(
            "SELECT result_json FROM analysis_cache "
            "WHERE document_id = ? AND prompt_version = ? AND model_id = ?",
            (document_id, prompt_version, model_id),
        ).fetchone()
    return json.loads(row[0]) if row else None