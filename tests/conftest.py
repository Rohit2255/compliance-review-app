import re
import zlib

import pytest

from app.pii import store
from app.pii.detector import build_analyzer


def fake_embed(texts):
    """Bag-of-words vectors: identical sentences match, unrelated ones do not."""
    vecs = []
    for t in texts:
        v = [0.0] * 256
        for w in re.findall(r"[a-z]+", t.lower()):
            v[zlib.crc32(w.encode()) % 256] += 1
        vecs.append(v)
    return vecs


@pytest.fixture(scope="session")
def analyzer():
    return build_analyzer()


@pytest.fixture(autouse=True)
def temp_db(tmp_path, monkeypatch):
    monkeypatch.setattr(store, "DB_PATH", str(tmp_path / "test.db"))


@pytest.fixture(autouse=True)
def fake_embeddings(monkeypatch):
    import app.embeddings as embeddings
    import app.main as main
    monkeypatch.setattr(main, "embed", fake_embed)
    monkeypatch.setattr(embeddings, "embed", fake_embed)