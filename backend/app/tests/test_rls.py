"""Row level security, exercised as Supabase's anon and authenticated database roles."""
import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from app.tests.conftest import make_member, make_user


def as_role(engine, role, user_id, sql, **params):
    with engine.connect().execution_options(isolation_level="READ COMMITTED") as c:
        c.execute(text(f"SET LOCAL ROLE {role}"))
        c.execute(text("SELECT set_config('request.jwt.claim.sub', :s, true)"), {"s": str(user_id or "")})
        try:
            return c.execute(text(sql), params).fetchall()
        finally:
            c.rollback()


@pytest.fixture
def engine():
    from app.database import get_engine
    return get_engine()


@pytest.mark.parametrize("table", ["memberships", "contact_information", "profiles", "invitations", "audit_logs"])
def test_anonymous_has_no_access(engine, table):
    make_member()
    with pytest.raises(DBAPIError, match="permission denied"):
        as_role(engine, "anon", None, f"SELECT * FROM {table}")


def test_members_see_only_their_own_rows(engine):
    a, b = make_user(phone="111"), make_user(phone="222")
    assert len(as_role(engine, "authenticated", a.id, "SELECT * FROM memberships")) == 1
    assert [r.phone for r in as_role(engine, "authenticated", a.id, "SELECT phone FROM contact_information")] == ["111"]


def test_masked_contact_function(engine):
    owner = make_user(phone="333", address="Home")
    viewer, outsider = make_user(), make_user(status="inactive")
    with engine.begin() as c:
        c.execute(text("UPDATE contact_information SET phone_visibility='members' WHERE membership_id=:m"),
                  {"m": owner.member_id})
    sql = "SELECT * FROM visible_contact(:m)"
    row = as_role(engine, "authenticated", viewer.id, sql, m=owner.member_id)[0]
    assert (row.phone, row.address, row.email) == ("333", None, None)
    assert as_role(engine, "authenticated", outsider.id, sql, m=owner.member_id)[0].phone is None
    assert as_role(engine, "authenticated", owner.id, sql, m=owner.member_id)[0].address == "Home"


def test_admin_roles_at_database_layer(engine):
    make_member()
    manager, content = make_user("membership_manager"), make_user("content_manager")
    assert len(as_role(engine, "authenticated", manager.id, "SELECT * FROM memberships")) == 3
    assert len(as_role(engine, "authenticated", content.id, "SELECT * FROM memberships")) == 1


def test_clients_cannot_write(engine):
    u = make_user()
    for sql in ("UPDATE memberships SET status='active' RETURNING 1",
                "INSERT INTO user_roles(user_id, role_id) VALUES (:u, 1) RETURNING 1",
                "DELETE FROM audit_logs RETURNING 1"):
        with pytest.raises(DBAPIError, match="permission denied"):
            as_role(engine, "authenticated", u.id, sql, u=u.id)


def test_drafts_hidden_from_anonymous(engine):
    with engine.begin() as c:
        c.execute(text("INSERT INTO news(title, body, published) VALUES ('d','d',false), ('p','p',true)"))
    assert [r.title for r in as_role(engine, "anon", None, "SELECT title FROM news")] == ["p"]


def test_audit_log_is_append_only_even_for_the_owner(engine):
    with engine.begin() as c:
        c.execute(text("INSERT INTO audit_logs(action, target_type) VALUES ('x','y')"))
    with pytest.raises(DBAPIError, match="append-only"):
        with engine.begin() as c:
            c.execute(text("DELETE FROM audit_logs"))
