from core.http import call
from core.store import secret

G = "https://graph.facebook.com/v19.0"
F = ["FB_PAGE_ID", "META_ACCESS_TOKEN"]


async def check(f):
    if not all(f.get(x) for x in F):
        return False, "الحقول ناقصة"
    code, _ = await call("GET", f"{G}/{f['FB_PAGE_ID']}", params={"fields": "name", "access_token": f["META_ACCESS_TOKEN"]})
    return code == 200, "متصل بنجاح" if code == 200 else f"رفض الطلب (HTTP {code})"


async def publish(post):
    page, tok = secret(F[0]), secret(F[1])
    if post.get("image_url"):
        code, _ = await call("POST", f"{G}/{page}/photos", data={"url": post["image_url"], "caption": post["text"], "access_token": tok})
    else:
        code, _ = await call("POST", f"{G}/{page}/feed", data={"message": post["text"], "access_token": tok})
    return code == 200, "تم النشر" if code == 200 else f"HTTP {code}"


def register(r):
    r.platform("facebook", label="Facebook Page", fields=F, check=check, publish=publish, emoji="📘")
