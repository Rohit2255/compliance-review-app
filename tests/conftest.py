import pytest

from app.pii import store
from app.pii.detector import build_analyzer


@pytest.fixture(scope="session")
def analyzer():
    return build_analyzer()


@pytest.fixture(autouse=True)
def temp_db(tmp_path, monkeypatch):
    monkeypatch.setattr(store, "DB_PATH", str(tmp_path / "test.db"))