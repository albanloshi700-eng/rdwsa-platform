"""Integration tests against a real PostgreSQL database.

Set TEST_DATABASE_URL to an EMPTY database whose name contains 'test'. It is wiped on every run.
"""
import os
import time
import uuid
from pathlib import Path

import pytest

URL = os.environ.get("TEST_DATABASE_URL", "")
if not URL or "test" not in URL.rsplit("/", 1)[-1]:
    raise pytest.UsageError("Set TEST_DATABASE_URL to a disposable database whose name contains 'test'")

SECRET = "test-jwt-secret-that-is-at-least-32-bytes-long"
os.environ.update(APP_ENV="test", DATABASE_URL=URL, SUPABASE_URL="http://supabase.test",
                  SUPABASE_ANON_KEY="anon-test", SUPABASE_SERVICE_ROLE_KEY="service-test",
                  SUPABASE_JWT_SECRET=SECRET, INVITATION_PEPPER="test-pepper-0123456789-0123456789",
                  FRONTEND_URL="http://front.test", CORS_ORIGINS="http://front.test",
                  EMAIL_PROVIDER="file", REQUIRE_ADMIN_MFA="false")
os.environ.pop("MIGRATION_DATABASE_URL", None)

import jwt  # noqa: E402
from alembic import command  # noqa: E402
from alembic.config import Config  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import create_engine, select, text  # noqa: E402

from app.config import get_settings  # noqa: E402
from app.database import get_sessionmaker  # noqa: E402
from app.main import app  # noqa: E402
from app.models import Membership, Profile, Role, UserRole  # noqa: E402
from app.services import email, members  # noqa: E402
from app.services.auth_provider import get_auth_provider  # noqa: E402
from app.services.storage import storage  # noqa: E402
from app.utils import ratelimit  # noqa: E402

ROOT = Path(__file__).resolve().parents[3]


def add_auth_user(address: str) -> uuid.UUID:
    with get_sessionmaker()() as db:
        uid = db.execute(text("INSERT INTO auth.users(email) VALUES (:e) RETURNING id"), {"e": address}).scalar()
        db.commit()
    return uid


class FakeAuth:
    """Stands in for Supabase's admin API; writes to the shim auth.users table."""

    def __init__(self):
        self.delay, self.fail, self.created, self.deleted = 0, False, [], []

    def create_unverified_user(self, address, password, redirect_to):
        time.sleep(self.delay)
        if self.fail:
            from app.utils.errors import AppError
            raise AppError("auth down", 503, "auth_unavailable")
        uid = add_auth_user(address)
        self.created.append(uid)
        return uid, f"http://supabase.test/verify?u={uid}"

    def delete_user(self, uid):
        self.deleted.append(uid)
        with get_sessionmaker()() as db:
            db.execute(text("DELETE FROM auth.users WHERE id=:i"), {"i": uid})
            db.commit()

    def get_user(self, uid):
        return {"email_confirmed_at": "2026-01-01T00:00:00Z"}


@pytest.fixture(scope="session", autouse=True)
def schema():
    engine = create_engine(get_settings().sqlalchemy_url, isolation_level="AUTOCOMMIT")
    with engine.connect() as c:
        cur = c.connection.cursor()
        cur.execute("DROP SCHEMA IF EXISTS public CASCADE; DROP SCHEMA IF EXISTS auth CASCADE; CREATE SCHEMA public")
        cur.execute((ROOT / "database" / "local_supabase_shim.sql").read_text())
    command.upgrade(Config(str(ROOT / "backend" / "alembic.ini")), "head")
    yield engine


@pytest.fixture(autouse=True)
def clean(schema, monkeypatch, tmp_path):
    with schema.connect() as c:
        c.exec_driver_sql("""TRUNCATE auth.users, profiles, memberships, news, events, committees, audit_logs,
            email_logs, import_batches, donations, expenses, transactions, contact_messages
            RESTART IDENTITY CASCADE""")
    ratelimit.reset()
    monkeypatch.setattr(email, "OUTBOX", tmp_path / "outbox")
    files = {}
    monkeypatch.setattr(storage, "upload", lambda b, p, d, content_type="image/webp": files.__setitem__((b, p), d))
    monkeypatch.setattr(storage, "remove", lambda b, p: files.pop((b, p), None))
    monkeypatch.setattr(storage, "signed_urls", lambda paths: {p: f"http://signed/{p}" for p in paths})
    yield files


@pytest.fixture
def auth_fake():
    fake = FakeAuth()
    app.dependency_overrides[get_auth_provider] = lambda: fake
    yield fake
    app.dependency_overrides.clear()


@pytest.fixture
def client(auth_fake):
    with TestClient(app) as c:
        yield c


@pytest.fixture
def db():
    with get_sessionmaker()() as session:
        yield session


def token(user_id, *, secret=SECRET, expires=600, aal="aal1", **claims):
    payload = {"sub": str(user_id), "aud": "authenticated", "iss": "http://supabase.test/auth/v1",
               "exp": int(time.time()) + expires, "aal": aal, **claims}
    return jwt.encode(payload, secret, algorithm="HS256")


def bearer(user_id, **kw):
    return {"Authorization": f"Bearer {token(user_id, **kw)}"}


def make_member(email_address=None, **data):
    email_address = email_address or f"{uuid.uuid4().hex[:8]}@example.com"
    with get_sessionmaker()() as session:
        m = members.create(session, {"full_name": "Test Person", "email": email_address, "category": "student",
                                     "status": "active", **data}, None, allow_duplicate=True)
        session.commit()
        return m.id


def make_user(role="member", *, membership=True, disabled=False, **member_data):
    address = member_data.pop("email", f"{uuid.uuid4().hex[:8]}@example.com")
    uid = add_auth_user(address)
    mid = make_member(address, **member_data) if membership else None
    with get_sessionmaker()() as session:
        session.add(Profile(id=uid, email=address, full_name=member_data.get("full_name", "Test Person"),
                            account_status="disabled" if disabled else "active"))
        session.flush()
        for name in {"member", role}:
            session.add(UserRole(user_id=uid, role_id=session.scalar(select(Role.id).where(Role.name == name))))
        if mid:
            session.get(Membership, mid).profile_id = uid
        session.commit()
    return type("U", (), {"id": uid, "member_id": mid, "email": address, "headers": bearer(uid)})()


@pytest.fixture
def admin():
    return make_user("super_admin", membership=False)
