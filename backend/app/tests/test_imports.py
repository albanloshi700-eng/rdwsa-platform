import io

from openpyxl import Workbook, load_workbook
from sqlalchemy import func, select

from app.models import Membership
from app.tests.conftest import make_member

HEADER = "full_name,email,phone,category,university,department,batch,graduation_year\n"


def upload(client, admin, data: bytes, name="m.csv"):
    return client.post("/api/v1/imports", files={"file": (name, data)}, headers=admin.headers)


def confirm(client, admin, batch):
    return client.post(f"/api/v1/imports/{batch['id']}/confirm", headers=admin.headers)


def test_valid_csv_preview_then_confirm(client, admin, db):
    csv = HEADER + "Ayesha,ayesha@example.com,01700,student,BRUR,CSE,12,\nBabul,babul@example.com,,alumni,DU,Law,9,2019\n"
    r = upload(client, admin, csv.encode())
    assert r.status_code == 201, r.text
    assert r.json()["summary"]["valid"] == 2
    assert db.scalar(select(func.count()).select_from(Membership)) == 0  # preview saves nothing
    done = confirm(client, admin, r.json()).json()
    assert done["summary"]["imported"] == 2 and len(done["member_ids"]) == 2
    assert confirm(client, admin, r.json()).status_code == 409


def test_valid_xlsx(client, admin):
    wb = Workbook()
    ws = wb.active
    ws.append(["full_name", "email", "category", "graduation_year"])
    ws.append(["Sumi", "sumi@example.com", "alumni", 2018])
    buf = io.BytesIO()
    wb.save(buf)
    r = upload(client, admin, buf.getvalue(), "m.xlsx")
    assert r.json()["summary"]["valid"] == 1
    assert confirm(client, admin, r.json()).json()["summary"]["imported"] == 1


def test_duplicates_and_invalid_rows_are_reported(client, admin):
    make_member("taken@example.com")
    csv = HEADER + ("Good,good@example.com,,student,,,,\nTaken,TAKEN@example.com,,student,,,,\n"
                    "Twice,good@example.com,,student,,,,\n,missing@example.com,,student,,,,\n"
                    "Bad,not-an-email,,student,,,,\n=cmd,x@example.com,,wizard,,,,1\n")
    r = upload(client, admin, csv.encode()).json()
    s = r["summary"]
    assert (s["total"], s["valid"], s["duplicate"], s["invalid"], s["skipped"]) == (6, 1, 2, 3, 5)
    report = client.get(f"/api/v1/imports/{r['id']}/errors.csv", headers=admin.headers).text
    assert "full_name is required" in report and "not a valid address" in report and "'=cmd" in report


def test_partial_failure_keeps_good_rows(client, admin):
    csv = HEADER + "A One,a1@example.com,,student,,,,\nB Two,b2@example.com,,student,,,,\n"
    r = upload(client, admin, csv.encode()).json()
    make_member("a1@example.com")  # added by someone else between preview and confirm
    s = confirm(client, admin, r).json()["summary"]
    assert (s["imported"], s["duplicate"]) == (1, 1)


def test_large_batch(client, admin):
    csv = HEADER + "".join(f"Member {i},m{i}@example.com,,student,,,,\n" for i in range(1200))
    r = upload(client, admin, csv.encode()).json()
    assert confirm(client, admin, r).json()["summary"]["imported"] == 1200


def test_rejected_files(client, admin):
    assert upload(client, admin, b"name\nx\n").status_code == 400
    assert upload(client, admin, b"not a zip", "m.xlsx").status_code == 400
    assert upload(client, admin, b"MZ", "m.exe").status_code == 400
    assert upload(client, admin, b"a" * (5 * 1024 * 1024 + 10)).status_code == 413


def test_templates(client, admin):
    assert "full_name,email" in client.get("/api/v1/imports/template.csv", headers=admin.headers).text
    xlsx = client.get("/api/v1/imports/template.xlsx", headers=admin.headers).content
    assert load_workbook(io.BytesIO(xlsx)).worksheets[0]["A1"].value == "full_name"
