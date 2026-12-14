import uuid
from datetime import datetime, timezone

from fastapi import UploadFile
from sqlalchemy.orm import Session

from app.services.storage import storage
from app.utils.errors import not_found
from app.utils.files import MAX_IMAGE_BYTES, process_image


def fetch(db: Session, model, item_id: uuid.UUID, label: str):
    row = db.get(model, item_id)
    if not row:
        raise not_found(label)
    return row


def stamp(row, published: bool) -> None:
    if published and not row.published_at:
        row.published_at = datetime.now(timezone.utc)
    row.published = published


def set_image(db: Session, row, bucket: str, file: UploadFile) -> str:
    name, data = process_image(file.file.read(MAX_IMAGE_BYTES + 1), file.filename or "")
    storage.upload(bucket, name, data)
    old, row.image_path = row.image_path, name
    db.commit()
    if old:
        storage.remove(bucket, old)
    return storage.public_url(bucket, name)


def news_dict(n) -> dict:
    return {"id": n.id, "title": n.title, "body": n.body, "published": n.published, "published_at": n.published_at,
            "image_url": storage.public_url("news-images", n.image_path)}


def event_dict(e) -> dict:
    return {"id": e.id, "title": e.title, "description": e.description, "location": e.location,
            "starts_at": e.starts_at, "ends_at": e.ends_at, "capacity": e.capacity, "published": e.published,
            "image_url": storage.public_url("event-images", e.image_path)}
