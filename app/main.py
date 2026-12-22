import os
import uuid

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from app.pii.detector import build_analyzer
from app.pii.masker import mask, unmask
from app.pii.store import load_document, load_mapping, save_document, save_mapping

app = FastAPI(title="Compliance Review App")
analyzer = build_analyzer()


class UploadBody(BaseModel):
    text: str


@app.post("/documents")
def upload(body: UploadBody):
    document_id = uuid.uuid4().hex[:8]
    result = mask(body.text, analyzer)
    save_mapping(document_id, result.mapping)
    save_document(document_id, result.masked_text)  # raw text is never stored
    return {"document_id": document_id, "pii_found": len(result.mapping)}


@app.get("/documents/{document_id}/masked")
def get_masked(document_id: str):
    try:
        return {"text": load_document(document_id)}
    except KeyError:
        raise HTTPException(404, "Document not found")


@app.get("/documents/{document_id}/rehydrated")
def get_rehydrated(document_id: str):
    """Officer view: real values restored at render time only."""
    try:
        return {"text": unmask(load_document(document_id), load_mapping(document_id))}
    except KeyError:
        raise HTTPException(404, "Document not found")


@app.get("/dev/payload/{document_id}")
def dev_payload(document_id: str):
    """Dev-only: what the outbound LLM payload would contain. Tokens only, never values."""
    if os.getenv("DEV_MODE") != "1":
        raise HTTPException(404, "Not found")
    try:
        return {"outbound_text": load_document(document_id),
                "tokens": list(load_mapping(document_id).keys())}
    except KeyError:
        raise HTTPException(404, "Document not found")