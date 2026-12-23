import re
import unicodedata

# Characters that render as nothing; attackers insert them to split a value (e.g. an SSN).
INVISIBLE_RE = re.compile("[\u200b\u200c\u200d\u2060\ufeff\u00ad]")

# Cyrillic letters that look like Latin ones.
LOOKALIKES = {
    "\u0430": "a", "\u0435": "e", "\u043e": "o", "\u0440": "p", "\u0441": "c",
    "\u0445": "x", "\u0443": "y", "\u0456": "i",
    "\u0410": "A", "\u0412": "B", "\u0415": "E", "\u041a": "K", "\u041c": "M",
    "\u041d": "H", "\u041e": "O", "\u0420": "P", "\u0421": "C", "\u0422": "T",
    "\u0425": "X", "\u0406": "I",
}
_WORD_RE = re.compile(r"\w+")
_LATIN = re.compile(r"[A-Za-z]")
_CYRILLIC = re.compile(r"[\u0400-\u04FF]")


def _fix_word(m):
    word = m.group(0)
    if _LATIN.search(word) and _CYRILLIC.search(word):  # mixed-script word = suspicious
        return "".join(LOOKALIKES.get(c, c) for c in word)
    return word


def normalize(text: str) -> str:
    """Neutralise common evasion tricks before PII detection and analysis.
    NFKC turns fullwidth digits/letters into ASCII; invisible characters are removed;
    mixed-script words (Latin + Cyrillic lookalikes) are mapped back to Latin."""
    text = unicodedata.normalize("NFKC", text)
    text = INVISIBLE_RE.sub("", text)
    return _WORD_RE.sub(_fix_word, text)