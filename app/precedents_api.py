from fastapi import APIRouter, HTTPException

from app import embeddings
from app.pii import store
from app.rules.precedents import find_similar

router = APIRouter()


@router.get("/documents/{document_id}/precedents")
def get_precedents(document_id: str):
    try:
        masked = store.load_document(document_id)
    except KeyError:
        raise HTTPException(404, "Document not found")
    return {"precedents": find_similar(masked, embeddings.embed)}