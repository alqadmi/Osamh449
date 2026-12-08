"""FastAPI: Webhook تليجرام + /health + /cron/tick (للتنبيهات وإبقاء الخدمة صاحية اختيارياً)."""
from contextlib import asynccontextmanager

from fastapi import BackgroundTasks, FastAPI, HTTPException, Request

import bot
import config
import guardian
import tg
from db import store

SEEN = []


@asynccontextmanager
async def lifespan(app):
    if config.TELEGRAM_BOT_TOKEN and config.PUBLIC_URL:
        print("[webhook]", tg.set_webhook(f"{config.PUBLIC_URL}/webhook", config.WEBHOOK_SECRET))
    if config.SUPABASE_URL and getattr(store, "fallback", False) and config.ADMIN_CHAT_ID:
        tg.send("⚠️ تعذّر الاتصال بـ Supabase؛ الخدمة تعمل على تخزين مؤقت وستضيع الجلسات عند النوم. تحقق من SUPABASE_URL/KEY.")
    yield


app = FastAPI(lifespan=lifespan)


@app.get("/")
@app.get("/health")
def health():
    return {"ok": True, "db": store.backend}


@app.post("/webhook")
async def webhook(request: Request, bg: BackgroundTasks):
    if request.headers.get("x-telegram-bot-api-secret-token") != config.WEBHOOK_SECRET:
        raise HTTPException(status_code=403)
    update = await request.json()
    uid = update.get("update_id")
    if uid in SEEN:
        return {"ok": True}
    SEEN.append(uid)
    del SEEN[:-200]
    bg.add_task(bot.handle_update, update)  # دالة عادية => تعمل في threadpool ولا تحجب الرد على تليجرام
    return {"ok": True}


@app.get("/cron/tick")
def tick(secret: str = ""):
    if secret != config.CRON_SECRET:
        raise HTTPException(status_code=403)
    msgs = guardian.check_alerts()
    for m in msgs:
        tg.send(m)
    return {"ok": True, "alerts": len(msgs)}
