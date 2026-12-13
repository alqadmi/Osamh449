from core.http import call
from core.store import secret

G = "https://graph.facebook.com/v19.0"
F = ["IG_BUSINESS_ID", "META_ACCESS_TOKEN"]


async def check(f):
    if not all(f.get(x) for x in F):
        return False, "الحقول ناقصة"
    code, _ = await call("GET", f"{G}/{f['IG_BUSINESS_ID']}", params={"fields": "username", "access_token": f["META_ACCESS_TOKEN"]})
    return code == 200, "متصل بنجاح" if code == 200 else f"رفض الطلب (HTTP {code})"


async def publish(post):
    ig, tok = secret(F[0]), secret(F[1])
    code, j = await call("POST", f"{G}/{ig}/media", data={"image_url": post["image_url"], "caption": post["text"][:2200], "access_token": tok})
    if code != 200 or not j or "id" not in j:
        return False, f"فشل إنشاء الوسيط (HTTP {code})"
    code, _ = await call("POST", f"{G}/{ig}/media_publish", data={"creation_id": j["id"], "access_token": tok})
    return code == 200, "تم النشر" if code == 200 else f"HTTP {code}"


def register(r):
    r.platform("instagram", label="Instagram Business", fields=F, check=check, publish=publish, needs_image=True, emoji="📸")
