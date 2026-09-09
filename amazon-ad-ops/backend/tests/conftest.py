from __future__ import annotations

import os

import pytest
from fastapi.testclient import TestClient

os.environ["AMAZON_AD_OPS_DATABASE_URL"] = "sqlite+pysqlite:///:memory:"

from app.database import Base, engine  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture(autouse=True)
def clean_database() -> None:
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture
def client() -> TestClient:
    with TestClient(app) as test_client:
        yield test_client
