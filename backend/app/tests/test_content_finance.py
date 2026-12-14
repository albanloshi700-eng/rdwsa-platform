import io

from PIL import Image

from app.tests.conftest import make_user


def png():
    buf = io.BytesIO()
    Image.new("RGB", (20, 20), "teal").save(buf, "PNG")
    return buf.getvalue()


def test_news_is_public_only_when_published(client, admin):
    r = client.post("/api/v1/news", json={"title": "Draft", "body": "text"}, headers=admin.headers)
    nid = r.json()["id"]
    assert client.get("/api/v1/public/news").json()["total"] == 0
    assert client.get(f"/api/v1/public/news/{nid}").status_code == 404
    client.put(f"/api/v1/news/{nid}", json={"title": "Live", "body": "text", "published": True}, headers=admin.headers)
    assert client.get("/api/v1/public/news").json()["items"][0]["title"] == "Live"
    img = client.post(f"/api/v1/news/{nid}/image", files={"file": ("a.png", png())}, headers=admin.headers)
    assert img.json()["image_url"].endswith(".webp")
    assert client.delete(f"/api/v1/news/{nid}", headers=admin.headers).status_code == 204


def test_event_registration_and_capacity(client, admin):
    body = {"title": "Reunion", "description": "d", "location": "Dhaka", "starts_at": "2099-01-01T10:00:00+06:00",
            "capacity": 1, "published": True}
    eid = client.post("/api/v1/events", json=body, headers=admin.headers).json()["id"]
    a, b = make_user(), make_user()
    url = f"/api/v1/events/{eid}/register"
    assert client.post(url, headers=a.headers).status_code == 201
    assert client.post(url, headers=a.headers).status_code == 409
    assert client.post(url, headers=b.headers).status_code == 409  # full
    assert client.get("/api/v1/events/mine/registrations", headers=a.headers).json() == [eid]
    assert client.delete(url, headers=a.headers).status_code == 204
    assert client.post(url, headers=b.headers).status_code == 201
    assert len(client.get(f"/api/v1/events/{eid}/registrations", headers=admin.headers).json()) == 1
    assert client.get("/api/v1/public/events").json()["total"] == 1


def test_committee_and_single_current(client, admin):
    owner = make_user(full_name="Chair Person")
    first = client.post("/api/v1/committees", json={"name": "EC", "term": "2025", "is_current": True},
                        headers=admin.headers).json()
    second = client.post("/api/v1/committees", json={"name": "EC", "term": "2026", "is_current": True},
                         headers=admin.headers).json()
    code = client.get("/api/v1/profiles/me", headers=owner.headers).json()["member_code"]
    client.post(f"/api/v1/committees/{second['id']}/members",
                json={"member_code": code, "designation": "President"}, headers=admin.headers)
    current = client.get("/api/v1/public/committees/current").json()
    assert current["term"] == "2026" and current["members"][0]["name"] == "Chair Person"
    assert owner.email not in str(current)
    terms = {c["id"]: c["is_current"] for c in client.get("/api/v1/public/committees").json()}
    assert terms[first["id"]] is False


def test_announcements_and_notifications(client, admin):
    active, inactive = make_user(), make_user(status="inactive")
    r = client.post("/api/v1/notifications/announce", json={"title": "Hello", "body": "All"}, headers=admin.headers)
    assert r.json()["recipients"] == 1
    mine = client.get("/api/v1/notifications", headers=active.headers).json()
    assert mine["unread"] == 1
    nid = mine["items"][0]["id"]
    assert client.post(f"/api/v1/notifications/{nid}/read", headers=inactive.headers).status_code == 404
    client.post("/api/v1/notifications/read-all", headers=active.headers)
    assert client.get("/api/v1/notifications", headers=active.headers).json()["unread"] == 0


def test_finance_ledger_and_reversal(client, admin):
    day = "2026-12-01"
    client.post("/api/v1/finance/donations", json={"donor_name": "A Donor", "amount": "500.50", "occurred_on": day},
                headers=admin.headers)
    client.post("/api/v1/finance/expenses", json={"title": "Books", "amount": "100", "occurred_on": day},
                headers=admin.headers)
    ledger = client.get("/api/v1/finance", headers=admin.headers).json()
    assert ledger["totals"]["balance"] == "400.50"
    tx = next(t for t in ledger["items"] if t["kind"] == "expense")["id"]
    assert client.post(f"/api/v1/finance/transactions/{tx}/reverse", headers=admin.headers).status_code == 201
    assert client.post(f"/api/v1/finance/transactions/{tx}/reverse", headers=admin.headers).status_code == 409
    assert client.get("/api/v1/finance", headers=admin.headers).json()["totals"]["balance"] == "500.50"


def test_profile_history_photo_and_ownership(client, clean):
    a, b = make_user(), make_user()
    r = client.post("/api/v1/profiles/me/education", json={"institution": "BRUR", "degree": "BSc"}, headers=a.headers)
    assert r.status_code == 201
    eid = r.json()["id"]
    assert client.delete(f"/api/v1/profiles/me/education/{eid}", headers=b.headers).status_code == 404
    assert client.delete(f"/api/v1/profiles/me/education/{eid}", headers=a.headers).status_code == 204
    ok = client.post("/api/v1/profiles/me/photo", files={"file": ("me.png", png())}, headers=a.headers)
    assert ok.status_code == 200 and ok.json()["photo_url"] and len(clean) == 1
    for name, data in (("run.exe", png()), ("fake.png", b"#!/bin/sh"), ("x.jpg", png())):
        r = client.post("/api/v1/profiles/me/photo", files={"file": (name, data)}, headers=a.headers)
        assert r.status_code == 400, name


def test_contact_form_and_site_content(client, admin):
    body = {"name": "Visitor", "email": "v@example.com", "subject": "Hi", "message": "A real question here"}
    assert client.post("/api/v1/public/contact", json=body).status_code == 201
    client.post("/api/v1/public/contact", json={**body, "website": "spam"})
    assert client.get("/api/v1/admin/messages", headers=admin.headers).json()["total"] == 1
    r = client.put("/api/v1/admin/site-content", json={"values": {"facebook_url": "javascript:alert(1)"}},
                   headers=admin.headers)
    assert r.status_code == 422
    assert client.put("/api/v1/admin/site-content", json={"values": {"about_history": "Founded."}},
                      headers=admin.headers).status_code == 200
    assert client.get("/api/v1/public/site").json()["about_history"] == "Founded."
    stats = client.get("/api/v1/public/stats").json()
    assert stats["members"] == 0
