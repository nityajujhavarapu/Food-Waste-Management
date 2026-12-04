from pathlib import Path
from uuid import uuid4

from fastapi import HTTPException, UploadFile

UPLOAD_DIR = Path(__file__).resolve().parents[2] / "uploads"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

IMAGE_TYPES = {
    "image/jpeg": (".jpg", ".jpeg"),
    "image/png": (".png",),
    "image/webp": (".webp",),
}
MAX_IMAGE_BYTES = 5 * 1024 * 1024


def _matches_image_signature(content_type: str, data: bytes) -> bool:
    if content_type == "image/jpeg":
        return data.startswith(b"\xff\xd8\xff")
    if content_type == "image/png":
        return data.startswith(b"\x89PNG\r\n\x1a\n")
    if content_type == "image/webp":
        return len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP"
    return False


async def store_image(upload: UploadFile) -> str:
    extensions = IMAGE_TYPES.get(upload.content_type or "")
    filename_extension = Path(upload.filename or "").suffix.lower()
    if not extensions or filename_extension not in extensions:
        raise HTTPException(status_code=415, detail="Upload a JPEG, PNG or WebP image")

    content = await upload.read(MAX_IMAGE_BYTES + 1)
    if not content or len(content) > MAX_IMAGE_BYTES:
        raise HTTPException(status_code=413, detail="Images must be smaller than 5 MB")
    if not _matches_image_signature(upload.content_type or "", content):
        raise HTTPException(status_code=415, detail="The uploaded file is not a valid image")

    extension = ".jpg" if upload.content_type == "image/jpeg" else filename_extension
    filename = f"{uuid4().hex}{extension}"
    path = UPLOAD_DIR / filename
    path.write_bytes(content)
    return f"/uploads/{filename}"


def remove_image(image_url: str | None):
    if not image_url or not image_url.startswith("/uploads/"):
        return
    filename = image_url.removeprefix("/uploads/")
    if Path(filename).name != filename:
        return
    (UPLOAD_DIR / filename).unlink(missing_ok=True)