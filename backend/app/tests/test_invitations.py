from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone

from sqlalchemy import select

from app.models import AuditLog, EmailLog, Invitation, Membership
from app.tests.conftest import make_member
from app.utils.security import hash_secret

PASSWORD = "correct-horse-battery"


def invite(client, admin, address="new@example.com", send=False):
    mid = make_member(address, status="pending_verification")
    r = client.post("/api/v1/invitations", json={"member_ids": [str(mid)], "send_email": send}, headers=admin.headers)
    assert r.status_code == 201, r.text
    item = r.json()["created"][0]
    return mid, item, item["link"].split("#token=")[1]


def register(client, secret, address="new@example.com"):
    return client.post("/api/v1/auth/register", json={"secret": secret, "email": address, "password": PASSWORD})


def test_only_hashes_are_stored(client, admin, db):
    _, item, token = invite(client, admin)
    inv = db.scalar(select(Invitation))
    assert inv.token_hash == hash_secret(token) and token not in inv.token_hash
    assert inv.code_hash == hash_secret(item["code"])
    dumped = str([a.meta for a in db.scalars(select(AuditLog))])
    assert token not in dumped and item["code"] not in dumped


def test_valid_invitation_links_existing_record(client, admin, auth_fake, db):
    mid, _, token = invite(client, admin)
    assert client.post("/api/v1/auth/invitations/check",
                       json={"secret": token, "email": "new@example.com"}).status_code == 200
    assert register(client, token).status_code == 201
    member = db.get(Membership, mid)
    assert member.profile_id == auth_fake.created[0]
    assert len(db.scalars(select(Membership)).all()) == 1
    inv = db.scalar(select(Invitation))
    assert inv.used_at and inv.use_count == 1 and inv.used_by == member.profile_id
    assert db.scalar(select(EmailLog.kind).where(EmailLog.kind == "verification"))


def test_code_works_in_any_spacing_and_case(client, admin):
    _, item, _ = invite(client, admin)
    assert register(client, item["code"].lower().replace("-", " ")).status_code == 201


def test_reused_invitation(client, admin):
    _, item, token = invite(client, admin)
    assert register(client, token).status_code == 201
    assert register(client, token).json()["error"]["code"] == "invitation_used"
    assert register(client, item["code"]).status_code == 410


def test_expired_invitation(client, admin, db):
    _, _, token = invite(client, admin)
    db.scalar(select(Invitation)).expires_at = datetime.now(timezone.utc) - timedelta(minutes=1)
    db.commit()
    assert register(client, token).json()["error"]["code"] == "invitation_expired"


def test_revoked_invitation(client, admin):
    _, item, token = invite(client, admin)
    assert client.post(f"/api/v1/invitations/{item['invitation_id']}/revoke", headers=admin.headers).status_code == 200
    assert register(client, token).json()["error"]["code"] == "invitation_revoked"


def test_wrong_email(client, admin, auth_fake):
    _, _, token = invite(client, admin)
    assert register(client, token, "someone@else.com").status_code == 400
    assert not auth_fake.created
    assert register(client, token).status_code == 201


def test_new_invitation_replaces_the_old_one(client, admin):
    mid, _, first = invite(client, admin)
    second = client.post("/api/v1/invitations", json={"member_ids": [str(mid)]}, headers=admin.headers)
    token = second.json()["created"][0]["link"].split("#token=")[1]
    assert register(client, first).status_code == 410
    assert register(client, token).status_code == 201
    again = client.post("/api/v1/invitations", json={"member_ids": [str(mid)]}, headers=admin.headers).json()
    assert again["created"] == [] and "already has an account" in again["skipped"][0]["reason"]


def test_simultaneous_redemption_creates_one_account(client, admin, auth_fake, db):
    _, _, token = invite(client, admin)
    auth_fake.delay = 0.6
    with ThreadPoolExecutor(2) as pool:
        codes = sorted(r.status_code for r in pool.map(lambda _: register(client, token), range(2)))
    assert codes == [201, 410]
    assert len(auth_fake.created) == 1


def test_failed_account_creation_leaves_invitation_usable(client, admin, auth_fake, db):
    _, _, token = invite(client, admin)
    auth_fake.fail = True
    assert register(client, token).status_code == 503
    assert db.scalar(select(Invitation)).used_at is None
    auth_fake.fail = False
    assert register(client, token).status_code == 201


def test_failed_verification_email_rolls_everything_back(client, admin, auth_fake, db, monkeypatch):
    from app.services import email
    _, _, token = invite(client, admin)
    monkeypatch.setattr(email, "send", lambda *a: email.SendResult("failed", "file", error="boom"))
    assert register(client, token).status_code == 502
    assert auth_fake.deleted == auth_fake.created
    db.expire_all()
    assert db.scalar(select(Invitation)).used_at is None


def test_no_open_registration(client):
    r = register(client, "x" * 43)
    assert r.status_code == 400


def test_email_delivery_is_tracked(client, admin, db):
    _, item, _ = invite(client, admin, send=True)
    inv = db.scalar(select(Invitation))
    assert inv.delivery_status == "captured" and inv.sent_at is None
    r = client.post(f"/api/v1/invitations/{inv.id}/resend", headers=admin.headers)
    assert r.status_code == 202
    states = {i["state"] for i in client.get("/api/v1/invitations", headers=admin.headers).json()["items"]}
    assert states == {"pending", "revoked"}


def test_sending_without_email_configuration_is_refused(client, admin, monkeypatch):
    from app.config import get_settings
    monkeypatch.setattr(get_settings(), "email_provider", "none")
    mid = make_member()
    r = client.post("/api/v1/invitations", json={"member_ids": [str(mid)], "send_email": True}, headers=admin.headers)
    assert r.status_code == 503 and r.json()["error"]["code"] == "email_not_configured"


def test_registration_rate_limit(client):
    codes = [register(client, "y" * 43).status_code for _ in range(10)]
    assert codes[-1] == 429
