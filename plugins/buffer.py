from core.http import call
from core.store import secret

F = ["BUFFER_ACCESS_TOKEN", "PROFILE_ID"]


async def check(f):
    if not all(f.get(x) for x in F):
        return False, "الحقول ناقصة"
    code, _ = await call("GET", f"https://api.bufferapp.com/1/profiles/{f['PROFILE_ID']}.json", params={"access_token": f["BUFFER_ACCESS_TOKEN"]})
    return code == 200, "متصل بنجاح" if code == 200 else f"رفض الطلب (HTTP {code})"


async def publish(post):
    data = {"access_token": secret(F[0]), "profile_ids[]": secret(F[1]), "text": post["text"]}
    if post.get("image_url"):
        data["media[photo]"] = post["image_url"]
    code, _ = await call("POST", "https://api.bufferapp.com/1/updates/create.json", data=data)
    return code == 200, "أُضيف للطابور" if code == 200 else f"HTTP {code}"


def register(r):
    r.platform("buffer", label="Buffer (واجهة قديمة)", fields=F, check=check, publish=publish, emoji="🗂️")
