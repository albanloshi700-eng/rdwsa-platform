import csv
import io
import zipfile
from datetime import datetime, timezone

from email_validator import EmailNotValidError, validate_email
from openpyxl import Workbook, load_workbook
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import ContactInformation, ImportBatch, ImportRow, Membership
from app.services import audit, members
from app.utils.errors import AppError, conflict
from app.utils.query import safe_cell

COLUMNS = ["full_name", "email", "phone", "district", "category", "status", "batch", "university", "department",
           "graduation_year", "profession", "organization", "address"]
REQUIRED = ["full_name", "email", "category"]
MAX_BYTES = 5 * 1024 * 1024
MAX_ROWS = 5000
BATCH_SIZE = 200


def template_csv() -> str:
    return ",".join(COLUMNS) + "\r\n"


def template_xlsx() -> bytes:
    wb = Workbook()
    ws = wb.active
    ws.title = "members"
    ws.append(COLUMNS)
    for i in range(len(COLUMNS)):
        ws.column_dimensions[chr(65 + i)].width = 20
    notes = wb.create_sheet("instructions")
    for line in ["Required: full_name, email, category (student or alumni)",
                 "status: active, inactive, suspended or pending_verification (default)",
                 "Enter phone numbers as text so leading zeros are kept", "One member per row. Keep the header row."]:
        notes.append([line])
    notes.column_dimensions["A"].width = 70
    out = io.BytesIO()
    wb.save(out)
    return out.getvalue()


def _cell(value) -> str:
    if value is None:
        return ""
    if isinstance(value, float) and value.is_integer():
        value = int(value)
    return str(value).strip()


def read_rows(filename: str, data: bytes) -> list[dict]:
    if len(data) > MAX_BYTES:
        raise AppError("The file must be 5 MB or smaller", 413, "file_too_large")
    name = filename.lower()
    if name.endswith(".csv"):
        try:
            text = data.decode("utf-8-sig")
            table = list(csv.reader(io.StringIO(text)))
        except (UnicodeDecodeError, csv.Error):
            raise AppError("Save the CSV with UTF-8 encoding and upload it again")
    elif name.endswith(".xlsx"):
        try:
            with zipfile.ZipFile(io.BytesIO(data)) as z:
                if sum(i.file_size for i in z.infolist()) > 50 * 1024 * 1024:
                    raise AppError("The workbook is too large when unpacked", 413, "file_too_large")
            ws = load_workbook(io.BytesIO(data), read_only=True, data_only=True).worksheets[0]
            table = []
            for row in ws.iter_rows(values_only=True):
                table.append([_cell(v) for v in row])
                if len(table) > MAX_ROWS + 1000:
                    break
        except AppError:
            raise
        except Exception:
            raise AppError("This is not a readable .xlsx workbook")
    else:
        raise AppError("Upload a .csv or .xlsx file")
    if not table:
        raise AppError("The file is empty")
    header = [_cell(h).lower().replace(" ", "_") for h in table[0]]
    missing = [c for c in REQUIRED if c not in header]
    if missing:
        raise AppError("Missing columns: " + ", ".join(missing))
    rows = []
    for number, raw in enumerate(table[1:], start=2):
        values = [_cell(v) for v in raw]
        if any(values):
            item = {h: values[i] if i < len(values) else "" for i, h in enumerate(header) if h in COLUMNS}
            rows.append({"row_number": number, "data": {k: v.lstrip("'") for k, v in item.items()}})
    if not rows:
        raise AppError("The file has a header but no data rows")
    if len(rows) > MAX_ROWS:
        raise AppError(f"Import at most {MAX_ROWS} rows at a time")
    return rows


def validate(data: dict) -> tuple[dict, list[str]]:
    errors = [f"{f} is required" for f in REQUIRED if not data.get(f)]
    clean = {k: (v or None) for k, v in data.items()}
    if data.get("email"):
        try:
            clean["email"] = validate_email(data["email"], check_deliverability=False).normalized.lower()
        except EmailNotValidError:
            errors.append("email is not a valid address")
    if data.get("category"):
        clean["category"] = data["category"].lower()
        if clean["category"] not in ("student", "alumni"):
            errors.append("category must be student or alumni")
    status = (data.get("status") or "pending_verification").lower()
    clean["status"] = status
    if status not in ("active", "inactive", "suspended", "pending_verification"):
        errors.append("status is not recognised")
    year = data.get("graduation_year")
    if year:
        if year.isdigit() and 1950 <= int(year) <= 2100:
            clean["graduation_year"] = int(year)
        else:
            errors.append("graduation_year must be a year between 1950 and 2100")
    if data.get("full_name") and len(data["full_name"]) > 120:
        errors.append("full_name is too long")
    if any(len(v or "") > 300 for v in data.values()):
        errors.append("a value is longer than 300 characters")
    return clean, errors


def preview(db: Session, filename: str, data: bytes, actor_id) -> ImportBatch:
    rows = read_rows(filename, data)
    emails = set(db.scalars(select(func.lower(Membership.email))))
    phones = set(db.scalars(select(ContactInformation.phone).where(ContactInformation.phone.isnot(None))))
    keys = {tuple((v or "").lower() for v in r) for r in db.execute(select(
        Membership.full_name, Membership.university, Membership.department, Membership.batch)) if all(r)}
    batch = ImportBatch(filename=filename[:200], total_rows=len(rows), created_by=actor_id)
    db.add(batch)
    db.flush()
    for row in rows:
        clean, errors = validate(row["data"])
        status = "invalid" if errors else "valid"
        if not errors:
            parts = [clean.get(k) for k in ("full_name", "university", "department", "batch")]
            key = tuple(p.lower() for p in parts) if all(parts) else None
            if clean["email"] in emails:
                errors = ["email already belongs to a member or appears earlier in this file"]
            elif clean.get("phone") and clean["phone"] in phones:
                errors = ["phone already belongs to a member or appears earlier in this file"]
            elif key and key in keys:
                errors = ["same name, university, department and batch as another record"]
            if errors:
                status = "duplicate"
            else:
                emails.add(clean["email"])
                if clean.get("phone"):
                    phones.add(clean["phone"])
                if key:
                    keys.add(key)
        db.add(ImportRow(batch_id=batch.id, row_number=row["row_number"], data=row["data"],
                         status=status, errors=errors))
    db.flush()
    return batch


def commit(db: Session, batch: ImportBatch, actor_id) -> None:
    locked = db.scalar(select(ImportBatch).where(ImportBatch.id == batch.id).with_for_update())
    if locked.status != "preview":
        raise conflict("This import has already been completed")
    rows = db.scalars(select(ImportRow).where(ImportRow.batch_id == batch.id, ImportRow.status == "valid")
                      .order_by(ImportRow.row_number)).all()
    for start in range(0, len(rows), BATCH_SIZE):
        for row in rows[start:start + BATCH_SIZE]:
            clean, _ = validate(row.data)
            payload = {k: clean.get(k) for k in COLUMNS}
            try:
                with db.begin_nested():  # one bad row must not abort the rest
                    m = members.create(db, payload, actor_id)
                row.status, row.membership_id = "imported", m.id
            except AppError as exc:
                row.status = "duplicate" if exc.status == 409 else "failed"
                row.errors = [exc.message]
            except Exception:
                row.status, row.errors = "failed", ["the database rejected this row"]
        db.flush()
    locked.status, locked.completed_at = "completed", datetime.now(timezone.utc)
    audit.record(db, actor_id, "import.completed", "import_batch", batch.id, **summary(db, locked))


def summary(db: Session, batch: ImportBatch) -> dict:
    counts = dict(db.execute(select(ImportRow.status, func.count()).where(ImportRow.batch_id == batch.id)
                             .group_by(ImportRow.status)).all())
    return {"total": batch.total_rows, "valid": counts.get("valid", 0), "imported": counts.get("imported", 0),
            "duplicate": counts.get("duplicate", 0), "invalid": counts.get("invalid", 0),
            "failed": counts.get("failed", 0),
            "skipped": counts.get("duplicate", 0) + counts.get("invalid", 0)}


def error_report(db: Session, batch: ImportBatch) -> str:
    out = io.StringIO()
    w = csv.writer(out)
    w.writerow(["row_number", "result", "errors", *COLUMNS])
    for r in db.scalars(select(ImportRow).where(ImportRow.batch_id == batch.id,
                        ImportRow.status.in_(["invalid", "duplicate", "failed"])).order_by(ImportRow.row_number)):
        w.writerow([r.row_number, r.status, "; ".join(r.errors), *[safe_cell(r.data.get(c, "")) for c in COLUMNS]])
    return out.getvalue()
