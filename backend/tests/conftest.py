import os
import pathlib
import tempfile

# Point the app at a throwaway SQLite file before it is imported (the engine is created at import).
_db_file = pathlib.Path(tempfile.mkdtemp()) / "test.db"
os.environ["DATABASE_URL"] = f"sqlite:///{_db_file.as_posix()}"

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402

PASSWORD = "Student@123"


@pytest.fixture(scope="session")
def client():
    with TestClient(app) as c:  # runs lifespan: create tables + seed
        yield c


@pytest.fixture(scope="session")
def login(client):
    def _login(usn="1RV22CS001", password=PASSWORD):
        return client.post("/auth/login", json={"usn": usn, "password": password})
    return _login


@pytest.fixture(scope="session")
def auth(login):
    return {"Authorization": f"Bearer {login().json()['access_token']}"}
