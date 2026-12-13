import base64
import os
import uuid

from .config import settings
from .http import call
from .store import secret

EXT = {"jpg": "image/jpeg", "jpeg": "image/jpeg", "png": "image/png", "webp": "image/webp"}


def base_url():
    return (secret("PUBLIC_BASE_URL") or os.getenv("RENDER_EXTERNAL_URL", "")).rstrip("/")


async def save(filename: str, b64: str):
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    if ext not in EXT:
        raise ValueError("الصيغ المدعومة: jpg, png, webp")
    raw = base64.b64decode(b64.split(",")[-1])
    if len(raw) > 8 * 1024 * 1024:
        raise ValueError("الحجم الأقصى 8MB")
    name = f"{uuid.uuid4().hex}.{ext}"
    if settings.supabase_url and settings.supabase_key:
        h = {"apikey": settings.supabase_key, "Authorization": f"Bearer {settings.supabase_key}",
             "Content-Type": EXT[ext], "x-upsert": "true"}
        code, _ = await call("POST", f"{settings.supabase_url}/storage/v1/object/media/{name}", content=raw, headers=h)
        if code in (200, 201):
            return f"{settings.supabase_url}/storage/v1/object/public/media/{name}"
    d = settings.data_dir / "uploads"
    d.mkdir(parents=True, exist_ok=True)
    (d / name).write_bytes(raw)
    return f"{base_url()}/uploads/{name}"
