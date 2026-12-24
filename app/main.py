import logging
import os
import uuid

from dotenv import load_dotenv
from fastapi import FastAPI, File, HTTPException, UploadFile
from pydantic import BaseModel

from app.decisions import router as decisions_router
from app.embeddings import embed
from app.inspection.agent import PROMPT_VERSION, analyze_document
from app.inspection.rehydrate import rehydrate
from app.llm.masked_client import MaskedLlmClient
from app.pii.detector import build_analyzer
from app.pii.masker import mask, unmask
from app.pii.store import (load_cached_analysis, load_document, load_mapping,
                           save_cached_analysis, save_document, save_mapping)
from app.rules.absence import check_absences
from app.rules.loader import load_rules
from app.precedents_api import router as precedents_router
from app.extract import UnsupportedFileError, extract_text
from pathlib import Path

from fastapi.responses import FileResponse

load_dotenv()
logger = logging.getLogger("compliance")

app = FastAPI(title="Compliance Review App")
app.include_router(decisions_router)
app.include_router(precedents_router)
analyzer = build_analyzer()


def get_model() -> str:
    return os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")


def get_client() -> MaskedLlmClient:
    return MaskedLlmClient(analyzer, os.environ["GROQ_API_KEY"], get_model())


class UploadBody(BaseModel):
    text: str

STATIC_DIR = Path(__file__).resolve().parent.parent / "static"


@app.get("/", include_in_schema=False)
def home():
    return FileResponse(STATIC_DIR / "index.html")    


@app.post("/documents")
def upload(body: UploadBody):
    document_id = uuid.uuid4().hex[:8]
    result = mask(body.text, analyzer)
    save_mapping(document_id, result.mapping)
    save_document(document_id, result.masked_text)  # raw text is never stored
    return {"document_id": document_id, "pii_found": len(result.mapping)}

MAX_UPLOAD_BYTES = 10 * 1024 * 1024


@app.post("/documents/upload-file")
async def upload_file(file: UploadFile = File(...)):
    data = await file.read()
    if len(data) > MAX_UPLOAD_BYTES:
        raise HTTPException(413, "File too large (max 10 MB).")
    try:
        text = extract_text(file.filename or "", data)
    except UnsupportedFileError as e:
        raise HTTPException(415, str(e))
    except Exception:
        raise HTTPException(422, "Could not read this file.")
    if not text.strip():
        raise HTTPException(422, "No text found in this file (scanned PDFs need OCR, "
                                 "which is not supported).")
    return upload(UploadBody(text=text))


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


@app.post("/documents/{document_id}/analyze")
def analyze(document_id: str, doc_type: str = "INVESTMENT_AGREEMENT"):
    try:
        masked = load_document(document_id)
        mapping = load_mapping(document_id)
    except KeyError:
        raise HTTPException(404, "Document not found")

    model = get_model()
    result = load_cached_analysis(document_id, PROMPT_VERSION, model)
    from_cache = result is not None

    if result is None:
        try:
            valid, discarded = analyze_document(document_id, masked, get_client(), load_rules())
        except Exception as e:  # AI down, rate-limited, bad key, leak guard...
            logger.error("Analysis failed for %s: %s", document_id, type(e).__name__)
            return {"status": "ai_unavailable",
                    "message": "AI analysis is unavailable right now. "
                               "The document can still be reviewed manually.",
                    "text": unmask(masked, mapping), "flags": []}
        result = {"flags": valid, "discarded_count": len(discarded)}
        save_cached_analysis(document_id, PROMPT_VERSION, model, result)

    # Missing-disclosure check: runs locally on the masked text, never cached.
    try:
        absences = check_absences(masked, doc_type, embed)
    except Exception as e:
        logger.error("Absence check failed for %s: %s", document_id, type(e).__name__)
        absences = []

    text, flags = rehydrate(masked, mapping, result["flags"] + absences)
    return {"status": "ok", "from_cache": from_cache, "doc_type": doc_type,
            "text": text, "flags": flags, "discarded_count": result["discarded_count"]}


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