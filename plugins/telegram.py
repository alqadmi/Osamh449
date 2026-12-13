from core.http import call
from core.store import secret

F = ["TELEGRAM_BOT_TOKEN", "ADMIN_CHAT_ID"]


async def check(f):
    if not all(f.get(x) for x in F):
        return False, "الحقول ناقصة"
    code, _ = await call("GET", f"https://api.telegram.org/bot{f['TELEGRAM_BOT_TOKEN']}/getMe")
    return code == 200, "متصل بنجاح" if code == 200 else f"رفض الطلب (HTTP {code})"


async def publish(post):
    tok, chat = secret(F[0]), secret(F[1])
    if post.get("image_url"):
        url, body = f"https://api.telegram.org/bot{tok}/sendPhoto", {"chat_id": chat, "photo": post["image_url"], "caption": post["text"][:1000]}
    else:
        url, body = f"https://api.telegram.org/bot{tok}/sendMessage", {"chat_id": chat, "text": post["text"][:4000]}
    code, _ = await call("POST", url, json=body)
    return code == 200, "تم" if code == 200 else f"HTTP {code}"


def register(r):
    r.platform("telegram", label="Telegram", fields=F, check=check, publish=publish, emoji="✈️")
