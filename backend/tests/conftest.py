import os

import pytest

# Tests run on a disposable database (its schema is dropped): set TEST_DATABASE_URL, e.g. .../LS_PORT_test
url = os.environ.get("TEST_DATABASE_URL")
if not url:
    pytest.exit("Set TEST_DATABASE_URL to an empty, disposable database", 2)
os.environ["DATABASE_URL"] = url
os.environ["JWT_SECRET"] = "test-secret-test-secret-test-secret"
os.environ["ROUTING_URL"] = os.environ["GEOCODER_URL"] = ""  # tests never leave this computer

from sqlalchemy import create_engine, text  # noqa: E402
from sqlalchemy.engine import make_url  # noqa: E402

_u = make_url(url)
if not _u.database.lower().endswith("_test"):
    pytest.exit("The test database name must end with _test", 2)
with create_engine(_u.set(database="postgres"), isolation_level="AUTOCOMMIT").connect() as _c:
    if not _c.exec_driver_sql("SELECT 1 FROM pg_database WHERE datname = %s", (_u.database,)).scalar():
        _c.exec_driver_sql(f'CREATE DATABASE "{_u.database}"')

from fastapi.testclient import TestClient  # noqa: E402

from app.core import ratelimit  # noqa: E402
from app.core.config import settings  # noqa: E402
from app.core.db import Base, SessionLocal, engine  # noqa: E402
from app.core.security import hash_secret  # noqa: E402
from app.main import app  # noqa: E402
from app.models import User  # noqa: E402
from app.seed import seed_basics  # noqa: E402

ADMIN = ("9999999999", "Admin-pass-1")


@pytest.fixture()
def client():
    """A fresh database for every test."""
    with engine.begin() as conn:
        conn.execute(text(f'DROP SCHEMA IF EXISTS "{settings.db_schema}" CASCADE'))
        conn.execute(text(f'CREATE SCHEMA "{settings.db_schema}"'))
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        seed_basics(db)
        db.add(User(mobile=ADMIN[0], full_name="Admin", pin_hash=hash_secret(ADMIN[1]), is_admin=True))
        db.commit()
    ratelimit.reset()
    return TestClient(app)


def login(client, mobile, pin):
    return client.post("/api/auth/login", json={"mobile": mobile, "pin": pin})


def auth(response):
    assert response.status_code == 200, response.text
    return {"Authorization": f"Bearer {response.json()['token']}"}


def register(client, mobile, name="Person"):
    return auth(client.post("/api/auth/register", json={"mobile": mobile, "pin": "4321", "full_name": name, "village_id": 1}))


@pytest.fixture()
def admin(client):
    return auth(login(client, *ADMIN))
