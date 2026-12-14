from sqlalchemy import select

from app.models import AuditLog, Membership
from app.tests.conftest import make_member, make_user

SECRETS = ("+8801700000001", "hidden@private.example", "12 Secret Lane")


def seed_alumnus(**visibility):
    u = make_user(full_name="Rahim Uddin", category="alumni", university="BRUR", department="CSE", batch="2015",
                  organization="Acme Labs", email="hidden@private.example", phone=SECRETS[0], address=SECRETS[2])
    return u


def assert_no_secrets(response):
    for secret in SECRETS:
        assert secret not in response.text


def test_create_update_duplicate_and_audit(client, admin, db):
    body = {"full_name": "Karim Mia", "email": "Karim@Example.com", "university": "BRUR", "department": "EEE",
            "batch": "2020", "phone": "01711111111"}
    r = client.post("/api/v1/members", json=body, headers=admin.headers)
    assert r.status_code == 201, r.text
    assert r.json()["email"] == "karim@example.com" and r.json()["member_code"].startswith("RDW-")
    assert not r.json()["registered"]
    assert client.post("/api/v1/members", json=body, headers=admin.headers).status_code == 409
    same_phone = {**body, "email": "other@example.com"}
    dup = client.post("/api/v1/members", json=same_phone, headers=admin.headers)
    assert dup.status_code == 409 and dup.json()["error"]["code"] == "probable_duplicate"
    assert client.post("/api/v1/members", json={**same_phone, "allow_duplicate": True},
                       headers=admin.headers).status_code == 201
    mid = r.json()["id"]
    up = client.patch(f"/api/v1/members/{mid}", json={"profession": "Engineer", "status": "active"},
                      headers=admin.headers)
    assert up.status_code == 200 and up.json()["status"] == "active"
    actions = set(db.scalars(select(AuditLog.action)))
    assert {"member.created", "member.updated", "member.status_changed"} <= actions


def test_archive_hides_and_restores(client, admin):
    mid = make_member(category="alumni", full_name="Gone Person")
    client.post(f"/api/v1/members/{mid}/archive", headers=admin.headers)
    assert client.get("/api/v1/public/alumni").json()["total"] == 0
    assert client.get("/api/v1/members?archived=true", headers=admin.headers).json()["total"] == 1
    client.post(f"/api/v1/members/{mid}/archive?restore=true", headers=admin.headers)
    assert client.get("/api/v1/public/alumni").json()["total"] == 1


def test_student_to_alumni_keeps_one_account(client, db):
    u = make_user()
    r = client.post("/api/v1/profiles/me/graduate", json={"graduation_year": 2026}, headers=u.headers)
    assert r.status_code == 200 and r.json()["category"] == "alumni"
    assert len(db.scalars(select(Membership).where(Membership.profile_id == u.id)).all()) == 1


def test_public_never_receives_private_data(client):
    seed_alumnus()
    r = client.get("/api/v1/public/alumni")
    assert r.json()["total"] == 1
    assert_no_secrets(r)
    card = r.json()["items"][0]
    assert not {"email", "phone", "address", "contact", "organization", "photo_url", "member_code"} & set(card)
    # A hidden organisation must not be discoverable through search either.
    assert client.get("/api/v1/public/alumni?organization=Acme").json()["total"] == 0


def test_members_see_only_fields_shared_with_members(client):
    owner = seed_alumnus()
    viewer = make_user()

    def contact():
        r = client.get("/api/v1/members/directory?q=Rahim", headers=viewer.headers)
        return r, r.json()["items"][0]["contact"]

    r, c = contact()
    assert c == {}
    assert_no_secrets(r)
    settings = {"email_visibility": "private", "phone_visibility": "members", "address_visibility": "private",
                "organization_visibility": "public", "photo_visibility": "members", "listed_publicly": True}
    assert client.put("/api/v1/profiles/me/privacy", json=settings, headers=owner.headers).status_code == 200
    r, c = contact()
    assert c == {"phone": SECRETS[0]}
    assert SECRETS[1] not in r.text and SECRETS[2] not in r.text
    public = client.get("/api/v1/public/alumni")
    assert_no_secrets(public)
    assert public.json()["items"][0]["organization"] == "Acme Labs"


def test_opting_out_of_public_listing(client):
    owner = seed_alumnus()
    settings = {"email_visibility": "public", "phone_visibility": "private", "address_visibility": "private",
                "organization_visibility": "private", "photo_visibility": "private", "listed_publicly": False}
    client.put("/api/v1/profiles/me/privacy", json=settings, headers=owner.headers)
    assert client.get("/api/v1/public/alumni").json()["total"] == 0


def test_admin_contact_access_is_logged(client, admin, db):
    owner = seed_alumnus()
    r = client.get(f"/api/v1/members/{owner.member_id}", headers=admin.headers)
    assert r.json()["phone"] == SECRETS[0]
    assert "member.contact_viewed" in set(db.scalars(select(AuditLog.action)))
    assert SECRETS[0] not in str([a.meta for a in db.scalars(select(AuditLog))])


def test_card_verification_exposes_nothing_private(client):
    owner = seed_alumnus()
    card = client.get("/api/v1/profiles/me/card", headers=owner.headers).json()
    token = card["verify_url"].split("#t=")[1]
    r = client.get(f"/api/v1/public/verify/{token}")
    assert set(r.json()) == {"full_name", "member_code", "category", "status"}
    assert_no_secrets(r)
    assert client.get("/api/v1/public/verify/unknown").status_code == 404


def test_validation_errors_and_pagination(client, admin):
    r = client.post("/api/v1/members", json={"full_name": "x", "email": "bad"}, headers=admin.headers)
    assert r.status_code == 422 and {d["field"] for d in r.json()["error"]["details"]} >= {"full_name", "email"}
    for i in range(5):
        make_member(full_name=f"Person {i}")
    page = client.get("/api/v1/members?size=2&page=3", headers=admin.headers).json()
    assert (page["total"], page["pages"], len(page["items"])) == (5, 3, 1)
    assert client.get("/api/v1/members?size=1000", headers=admin.headers).status_code == 422
    assert client.get("/api/v1/members?q=%25", headers=admin.headers).json()["total"] == 0
    assert client.get("/api/v1/members/00000000-0000-0000-0000-000000000000",
                      headers=admin.headers).status_code == 404


def test_export_neutralises_spreadsheet_formulas(client, admin):
    make_member(full_name="=HYPERLINK(1)")
    r = client.get("/api/v1/members/export.csv", headers=admin.headers)
    assert "'=HYPERLINK(1)" in r.text
