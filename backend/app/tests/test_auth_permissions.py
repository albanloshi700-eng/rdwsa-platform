import httpx
import pytest

from app.services.auth_provider import SupabaseAuthProvider
from app.tests.conftest import bearer, make_member, make_user
from app.utils.errors import AppError


def test_valid_token(client):
    u = make_user()
    r = client.get("/api/v1/auth/me", headers=u.headers)
    assert r.status_code == 200 and r.json()["roles"] == ["member"] and not r.json()["is_admin"]


@pytest.mark.parametrize("headers", [{}, {"Authorization": "Bearer nonsense"}])
def test_missing_or_garbage_token(client, headers):
    assert client.get("/api/v1/auth/me", headers=headers).status_code == 401


def test_forged_expired_and_wrong_audience_tokens(client):
    u = make_user("super_admin")
    forged = bearer(u.id, secret="another-secret-that-is-also-32-bytes-long!!")
    assert client.get("/api/v1/auth/me", headers=forged).status_code == 401
    expired = client.get("/api/v1/auth/me", headers=bearer(u.id, expires=-120))
    assert expired.status_code == 401 and expired.json()["error"]["code"] == "token_expired"
    assert client.get("/api/v1/auth/me", headers=bearer(u.id, aud="anon")).status_code == 401


def test_disabled_account_is_blocked(client):
    u = make_user(disabled=True)
    r = client.get("/api/v1/auth/me", headers=u.headers)
    assert r.status_code == 403 and r.json()["error"]["code"] == "account_disabled"


def test_public_visitor_is_rejected_from_protected_routes(client):
    for path in ("/members", "/members/directory", "/admin/stats", "/invitations", "/finance", "/profiles/me"):
        assert client.get("/api/v1" + path).status_code == 401, path


@pytest.mark.parametrize("role,allowed", [
    ("member", set()),
    ("membership_manager", {"/members", "/invitations", "/imports", "/admin/stats", "/roles/users"}),
    ("content_manager", {"/news", "/events", "/admin/stats", "/admin/messages"}),
    ("finance_manager", {"/finance", "/admin/stats"}),
    ("super_admin", {"/members", "/invitations", "/imports", "/admin/stats", "/roles/users", "/news", "/events",
                     "/admin/messages", "/finance", "/admin/audit-logs"}),
])
def test_role_matrix(client, role, allowed):
    u = make_user(role)
    for path in ["/members", "/invitations", "/imports", "/admin/stats", "/roles/users", "/news", "/events",
                 "/admin/messages", "/finance", "/admin/audit-logs"]:
        status = client.get("/api/v1" + path, headers=u.headers).status_code
        assert status == (200 if path in allowed else 403), (role, path, status)


def test_inactive_member_cannot_use_directory(client):
    u = make_user(status="inactive")
    assert client.get("/api/v1/members/directory", headers=u.headers).status_code == 403
    assert client.get("/api/v1/profiles/me", headers=u.headers).status_code == 200


def test_role_escalation_is_blocked(client, admin):
    manager = make_user("membership_manager")
    target = make_user()
    body = {"role": "super_admin"}
    assert client.post(f"/api/v1/roles/users/{manager.id}/grant", json=body, headers=manager.headers).status_code == 403
    assert client.post(f"/api/v1/roles/users/{target.id}/grant", json=body, headers=manager.headers).status_code == 403
    assert client.post(f"/api/v1/roles/users/{admin.id}/grant", json=body, headers=admin.headers).status_code == 403
    r = client.put(f"/api/v1/roles/users/{admin.id}/status", json={"account_status": "disabled"},
                   headers=manager.headers)
    assert r.status_code == 403


def test_super_admin_manages_roles_and_accounts(client, admin):
    target = make_user()
    url = f"/api/v1/roles/users/{target.id}"
    assert client.post(url + "/grant", json={"role": "content_manager"}, headers=admin.headers).status_code == 200
    assert client.get("/api/v1/news", headers=target.headers).status_code == 200
    assert client.post(url + "/revoke", json={"role": "content_manager"}, headers=admin.headers).status_code == 200
    assert client.get("/api/v1/news", headers=target.headers).status_code == 403
    client.put(url + "/status", json={"account_status": "disabled"}, headers=admin.headers)
    assert client.get("/api/v1/auth/me", headers=target.headers).status_code == 403
    client.put(url + "/status", json={"account_status": "active"}, headers=admin.headers)
    assert client.get("/api/v1/auth/me", headers=target.headers).status_code == 200


def test_member_cannot_change_official_fields(client):
    u = make_user()
    for field, value in (("status", "active"), ("member_code", "RDW-1"), ("category", "alumni")):
        r = client.patch("/api/v1/profiles/me", json={field: value}, headers=u.headers)
        assert r.status_code == 422, field


def test_admin_mfa_requirement(client, admin, monkeypatch):
    from app.config import get_settings
    monkeypatch.setattr(get_settings(), "require_admin_mfa", True)
    r = client.get("/api/v1/admin/stats", headers=admin.headers)
    assert r.status_code == 403 and r.json()["error"]["code"] == "mfa_required"
    assert client.get("/api/v1/admin/stats", headers=bearer(admin.id, aal="aal2")).status_code == 200


def test_supabase_provider_requests_a_verification_link():
    seen = {}

    def handler(request):
        seen["path"], seen["auth"] = request.url.path, request.headers["authorization"]
        return httpx.Response(200, json={"id": "11111111-1111-1111-1111-111111111111", "action_link": "http://x/v"})

    provider = SupabaseAuthProvider(httpx.MockTransport(handler))
    uid, link = provider.create_unverified_user("a@b.com", "a-long-password", "http://front.test/login.html")
    assert str(uid).startswith("1111") and link == "http://x/v"
    assert seen == {"path": "/auth/v1/admin/generate_link", "auth": "Bearer service-test"}


def test_supabase_provider_reports_existing_account():
    provider = SupabaseAuthProvider(httpx.MockTransport(
        lambda r: httpx.Response(422, json={"msg": "User already registered"})))
    with pytest.raises(AppError) as err:
        provider.create_unverified_user("a@b.com", "a-long-password", "http://x")
    assert err.value.status == 409


def test_security_headers_and_cors(client):
    r = client.get("/api/v1/public/site", headers={"Origin": "http://evil.test"})
    assert r.headers["x-content-type-options"] == "nosniff"
    assert "access-control-allow-origin" not in r.headers
    ok = client.get("/api/v1/public/site", headers={"Origin": "http://front.test"})
    assert ok.headers["access-control-allow-origin"] == "http://front.test"
