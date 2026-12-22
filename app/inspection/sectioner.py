import re
from dataclasses import dataclass


@dataclass
class Section:
    index: int
    text: str
    start: int  # position in the full document
    end: int


_PARAGRAPH_RE = re.compile(r"\S[\s\S]*?(?=\n\s*\n|\Z)")


def split_sections(text: str) -> list[Section]:
    """Split on blank lines, remembering where each section sits in the document."""
    sections = []
    for m in _PARAGRAPH_RE.finditer(text):
        body = m.group(0).rstrip()
        sections.append(Section(len(sections), body, m.start(), m.start() + len(body)))
    return sections