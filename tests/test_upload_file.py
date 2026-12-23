from fastapi.testclient import TestClient

import app.main as main
from tests.test_extract import make_docx

client = TestClient(main.app)


def test_docx_upload_masks_header_and_footer_pii():
    r = client.post("/documents/upload-file", files={"file": ("contract.docx", make_docx())})
    assert r.status_code == 200
    doc_id = r.json()["document_id"]
    masked = client.get(f"/documents/{doc_id}/masked").json()["text"]
    for secret in ["Jane Smith", "987-65-4321", "AC-99120"]:
        assert secret not in masked
    assert "We guarantee" in masked


def test_unsupported_file_type_is_rejected():
    r = client.post("/documents/upload-file", files={"file": ("a.exe", b"data")})
    assert r.status_code == 415


def test_empty_file_is_rejected():
    r = client.post("/documents/upload-file", files={"file": ("a.txt", b"   ")})
    assert r.status_code == 422