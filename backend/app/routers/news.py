import uuid

from fastapi import APIRouter, Depends, Query, Response, UploadFile
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies.auth import CurrentUser, require
from app.models import News
from app.routers.content_common import fetch, news_dict, set_image, stamp
from app.schemas.content import NewsIn
from app.services import audit
from app.services.storage import storage
from app.utils.query import paginate

router = APIRouter(prefix="/news", tags=["news (admin)"])
manage = require("content.manage")


@router.get("")
def list_all(page: int = Query(1, ge=1), size: int = Query(20, ge=1, le=100), db: Session = Depends(get_db),
             user: CurrentUser = Depends(manage)):
    result = paginate(db, select(News).order_by(News.created_at.desc()), page, size)
    result["items"] = [news_dict(n) for n in result["items"]]
    return result


def _save(db, user, row, body: NewsIn):
    was = bool(row.published)
    row.title, row.body = body.title, body.body
    stamp(row, body.published)
    db.add(row)
    db.flush()
    if was != body.published:
        audit.record(db, user.id, "news.published" if body.published else "news.unpublished", "news", row.id)
    else:
        audit.record(db, user.id, "news.saved", "news", row.id)
    db.commit()
    return news_dict(row)


@router.post("", status_code=201)
def create(body: NewsIn, db: Session = Depends(get_db), user: CurrentUser = Depends(manage)):
    return _save(db, user, News(created_by=user.id, published=False), body)


@router.put("/{item_id}")
def edit(item_id: uuid.UUID, body: NewsIn, db: Session = Depends(get_db), user: CurrentUser = Depends(manage)):
    return _save(db, user, fetch(db, News, item_id, "News item"), body)


@router.post("/{item_id}/image")
def image(item_id: uuid.UUID, file: UploadFile, db: Session = Depends(get_db), user: CurrentUser = Depends(manage)):
    return {"image_url": set_image(db, fetch(db, News, item_id, "News item"), "news-images", file)}


@router.delete("/{item_id}", status_code=204)
def remove(item_id: uuid.UUID, db: Session = Depends(get_db), user: CurrentUser = Depends(manage)):
    row = fetch(db, News, item_id, "News item")
    path = row.image_path
    db.delete(row)
    audit.record(db, user.id, "news.deleted", "news", item_id)
    db.commit()
    if path:
        storage.remove("news-images", path)
    return Response(status_code=204)
