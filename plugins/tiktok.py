"""TikTok photo posts via Content Posting API.
Requirements (outside this code): a TikTok developer app with Content Posting API, a verified domain/URL prefix
for the image host, and audit approval for public posts (unaudited apps can only post privately: SELF_ONLY)."""
from core.http import call
from core.store import secret, store

F = ["TIKTOK_ACCESS_TOKEN"]
API = "https://open.tiktokapis.com/v2"


async def refresh():
    ck, cs, rt = secret("TIKTOK_CLIENT_KEY"), secret("TIKTOK_CLIENT_SECRET"), secret("TIKTOK_REFRESH_TOKEN")
    if not (ck and cs and rt):
        return False
    code, j = await call("POST", f"{API}/oauth/token/", data={"client_key": ck, "client_secret": cs, "grant_type": "refresh_token", "refresh_token": rt})
    if code != 200 or not j or "access_token" not in j:
        return False
    sec = store.get("secrets", {})
    sec["TIKTOK_ACCESS_TOKEN"] = j["access_token"]
    if j.get("refresh_token"):
        sec["TIKTOK_REFRESH_TOKEN"] = j["refresh_token"]
    await store.set("secrets", sec)
    return True


async def check(f):
    if not f.get("TIKTOK_ACCESS_TOKEN"):
        return False, "الحقول ناقصة"
    code, _ = await call("GET", f"{API}/user/info/", params={"fields": "open_id,display_name"}, headers={"Authorization": f"Bearer {f['TIKTOK_ACCESS_TOKEN']}"})
    return code == 200, "متصل بنجاح" if code == 200 else f"رفض الطلب (HTTP {code}) - راجع الصلاحيات والتوكن"


async def publish(post):
    body = {"post_info": {"title": post["text"][:90], "description": post["text"][:4000],
                          "privacy_level": secret("TIKTOK_PRIVACY") or "SELF_ONLY", "disable_comment": False, "auto_add_music": True},
            "source_info": {"source": "PULL_FROM_URL", "photo_cover_index": 0, "photo_images": [post["image_url"]]},
            "post_mode": "DIRECT_POST", "media_type": "PHOTO"}
    for attempt in (0, 1):
        h = {"Authorization": f"Bearer {secret(F[0])}", "Content-Type": "application/json; charset=UTF-8"}
        code, j = await call("POST", f"{API}/post/publish/content/init/", json=body, headers=h)
        if code == 401 and attempt == 0 and await refresh():
            continue
        ok = code == 200 and (j or {}).get("error", {}).get("code") == "ok"
        return ok, "أُرسل إلى تيك توك" if ok else f"رفض تيك توك (HTTP {code}): {((j or {}).get('error') or {}).get('code', '')}"


def register(r):
    r.platform("tiktok", label="TikTok", fields=F, check=check, publish=publish, needs_image=True, emoji="🎵")
