import io
import uuid

from PIL import Image, ImageOps, UnidentifiedImageError

from app.utils.errors import AppError

MAX_IMAGE_BYTES = 3 * 1024 * 1024
ALLOWED = {"JPEG": {"jpg", "jpeg"}, "PNG": {"png"}, "WEBP": {"webp"}}
Image.MAX_IMAGE_PIXELS = 30_000_000


def process_image(data: bytes, filename: str) -> tuple[str, bytes]:
    """Validate an upload and re-encode it, which strips EXIF/GPS data and any hidden payload."""
    if len(data) > MAX_IMAGE_BYTES:
        raise AppError("Image must be 3 MB or smaller", 413, "file_too_large")
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    try:
        img = Image.open(io.BytesIO(data))
        if img.format not in ALLOWED or ext not in ALLOWED[img.format]:
            raise AppError("Upload a JPG, PNG or WebP image whose extension matches its content")
        img = ImageOps.exif_transpose(img)
        img.thumbnail((1600, 1600))
        out = io.BytesIO()
        img.convert("RGBA" if img.mode in ("RGBA", "LA", "P") else "RGB").save(out, "WEBP", quality=85)
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError):
        raise AppError("The file is not a readable image")
    return f"{uuid.uuid4().hex}.webp", out.getvalue()
