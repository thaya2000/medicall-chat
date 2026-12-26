import os
import tempfile

# Tests use their own throwaway database and never call a real model.
_dir = tempfile.mkdtemp(prefix="medicall-test-")
os.environ.update(
    DATABASE_URL=f"sqlite:///{_dir}/test.db", CHROMA_PERSIST_DIR=f"{_dir}/chroma",
    STAFF_KEY="test-key", OPENAI_API_KEY="", GEMINI_API_KEY="", SMTP_HOST="",
)

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.database import Base, engine, init_db  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture
def client():
    init_db()
    yield TestClient(app)
    Base.metadata.drop_all(engine)
