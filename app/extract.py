import io

from docx import Document
from pypdf import PdfReader


class UnsupportedFileError(Exception):
    pass


def extract_text(filename: str, data: bytes) -> str:
    name = filename.lower()
    if name.endswith(".txt"):
        return data.decode("utf-8", errors="replace")
    if name.endswith(".pdf"):
        reader = PdfReader(io.BytesIO(data))
        pages = [(page.extract_text() or "").strip() for page in reader.pages]
        return "\n\n".join(p for p in pages if p)
    if name.endswith(".docx"):
        return _docx_text(data)
    raise UnsupportedFileError("Only .txt, .pdf and .docx files are supported.")


def _docx_text(data: bytes) -> str:
    doc = Document(io.BytesIO(data))

    headers, footers = [], []
    for section in doc.sections:
        for part in (section.header, section.first_page_header, section.even_page_header):
            headers += [p.text for p in part.paragraphs if p.text.strip()]
        for part in (section.footer, section.first_page_footer, section.even_page_footer):
            footers += [p.text for p in part.paragraphs if p.text.strip()]

    body = [p.text for p in doc.paragraphs if p.text.strip()]
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                body += [p.text for p in cell.paragraphs if p.text.strip()]

    headers = list(dict.fromkeys(headers))  # same header repeats across sections
    footers = list(dict.fromkeys(footers))
    return "\n\n".join(headers + body + footers)