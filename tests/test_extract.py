import io

import pytest
from docx import Document

from app.extract import UnsupportedFileError, extract_text
from app.pii.masker import mask


def make_docx() -> bytes:
    doc = Document()
    section = doc.sections[0]
    section.header.is_linked_to_previous = False
    section.footer.is_linked_to_previous = False
    section.header.paragraphs[0].text = "Client: Jane Smith, SSN 987-65-4321"
    section.footer.paragraphs[0].text = "Account #AC-99120"
    doc.add_paragraph("We guarantee an 18% annual return.")
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def test_txt_is_decoded():
    assert extract_text("a.txt", b"Hello world") == "Hello world"


def test_unsupported_type_is_refused():
    with pytest.raises(UnsupportedFileError):
        extract_text("a.exe", b"data")


def test_docx_header_footer_and_body_are_extracted():
    text = extract_text("a.docx", make_docx())
    assert "Jane Smith" in text            # header
    assert "AC-99120" in text              # footer
    assert "We guarantee an 18%" in text   # body


def test_pii_hidden_in_docx_header_and_footer_is_masked(analyzer):
    text = extract_text("a.docx", make_docx())
    masked = mask(text, analyzer).masked_text
    for secret in ["Jane Smith", "987-65-4321", "AC-99120"]:
        assert secret not in masked