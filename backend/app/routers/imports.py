import uuid

from fastapi import APIRouter, Depends, Query, Response, UploadFile
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies.auth import CurrentUser, require
from app.models import ImportBatch, ImportRow
from app.services import imports
from app.utils.errors import forbidden, not_found
from app.utils.query import paginate

router = APIRouter(prefix="/imports", tags=["imports"])
manage = require("imports.manage")
XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


def _batch(db: Session, batch_id: uuid.UUID) -> ImportBatch:
    batch = db.get(ImportBatch, batch_id)
    if not batch:
        raise not_found("Import")
    return batch


def _view(db: Session, batch: ImportBatch) -> dict:
    ids = db.scalars(select(ImportRow.membership_id).where(ImportRow.batch_id == batch.id,
                                                           ImportRow.membership_id.isnot(None))).all()
    return {"id": batch.id, "filename": batch.filename, "status": batch.status, "created_at": batch.created_at,
            "summary": imports.summary(db, batch), "member_ids": ids}


@router.get("/template.csv")
def template_csv(user: CurrentUser = Depends(manage)):
    return Response(imports.template_csv(), media_type="text/csv",
                    headers={"Content-Disposition": "attachment; filename=rdwsa-members-template.csv"})


@router.get("/template.xlsx")
def template_xlsx(user: CurrentUser = Depends(manage)):
    return Response(imports.template_xlsx(), media_type=XLSX,
                    headers={"Content-Disposition": "attachment; filename=rdwsa-members-template.xlsx"})


@router.get("")
def history(db: Session = Depends(get_db), user: CurrentUser = Depends(manage)):
    rows = db.scalars(select(ImportBatch).order_by(ImportBatch.created_at.desc()).limit(20)).all()
    return [_view(db, b) for b in rows]


@router.post("", status_code=201)
def upload(file: UploadFile, db: Session = Depends(get_db), user: CurrentUser = Depends(manage)):
    batch = imports.preview(db, file.filename or "upload", file.file.read(imports.MAX_BYTES + 1), user.id)
    db.commit()
    return _view(db, batch)


@router.get("/{batch_id}")
def detail(batch_id: uuid.UUID, db: Session = Depends(get_db), user: CurrentUser = Depends(manage)):
    return _view(db, _batch(db, batch_id))


@router.get("/{batch_id}/rows")
def rows(batch_id: uuid.UUID, status: str | None = None, page: int = Query(1, ge=1),
         size: int = Query(25, ge=1, le=200), db: Session = Depends(get_db), user: CurrentUser = Depends(manage)):
    _batch(db, batch_id)
    stmt = select(ImportRow).where(ImportRow.batch_id == batch_id).order_by(ImportRow.row_number)
    if status:
        stmt = stmt.where(ImportRow.status == status)
    result = paginate(db, stmt, page, size)
    result["items"] = [{"row_number": r.row_number, "status": r.status, "errors": r.errors, "data": r.data}
                       for r in result["items"]]
    return result


@router.post("/{batch_id}/confirm")
def confirm(batch_id: uuid.UUID, db: Session = Depends(get_db), user: CurrentUser = Depends(manage)):
    if "members.status" not in user.permissions:
        raise forbidden()
    batch = _batch(db, batch_id)
    imports.commit(db, batch, user.id)
    db.commit()
    db.refresh(batch)
    return _view(db, batch)


@router.get("/{batch_id}/errors.csv")
def errors(batch_id: uuid.UUID, db: Session = Depends(get_db), user: CurrentUser = Depends(manage)):
    return Response("﻿" + imports.error_report(db, _batch(db, batch_id)), media_type="text/csv",
                    headers={"Content-Disposition": "attachment; filename=rdwsa-import-errors.csv"})
