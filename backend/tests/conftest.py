"""Configuration pytest : base SQLite en mémoire partagée et environnement de test."""

import os
import tempfile

# L'environnement doit être posé AVANT tout import de l'application.
os.environ["DATABASE_URL"] = "sqlite://"
os.environ["JWT_SECRET"] = "secret-de-test-a-changer"
os.environ["DOCUMENTS_DIR"] = os.path.join(tempfile.gettempdir(), "resigest-tests")
os.environ["MODEL_PATH"] = ""

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import create_engine  # noqa: E402
from sqlalchemy.orm import sessionmaker  # noqa: E402
from sqlalchemy.pool import StaticPool  # noqa: E402

from app.core.database import Base, get_db  # noqa: E402
from app.main import app  # noqa: E402

engine = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


@pytest.fixture(autouse=True)
def _base_neuve():
    """Recrée le schéma avant chaque test (base jetable)."""
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    yield


def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db


@pytest.fixture()
def client():
    return TestClient(app)


@pytest.fixture()
def db():
    session = TestingSessionLocal()
    yield session
    session.close()
