"""Entry point. You should never need to edit this file: add features as files in plugins/."""
import asyncio
import os
from contextlib import asynccontextmanager
from pathlib import Path

import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles

from core import api, scheduler
from core.config import settings
from core.registry import load_plugins, registry
from core.store import store

BASE = Path(__file__).parent


@asynccontextmanager
async def lifespan(app):
    await store.load()
    task = asyncio.create_task(scheduler.loop())
    yield
    task.cancel()


app = FastAPI(title="5 AI Agents Studio", version="2.0.0", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

load_plugins()
app.include_router(api.router)
for r in registry.routers:
    app.include_router(r)

(settings.data_dir / "uploads").mkdir(parents=True, exist_ok=True)
app.mount("/uploads", StaticFiles(directory=str(settings.data_dir / "uploads")), name="uploads")
app.mount("/static", StaticFiles(directory=str(BASE / "static")), name="static")

FALLBACK = "<!DOCTYPE html><html lang='ar' dir='rtl'><head><meta charset='utf-8'><title>Studio</title></head><body style='background:#0e0c0a;color:#f0d9a0;font-family:sans-serif;padding:30px'><h2>الخادم يعمل ✅</h2><p>ضع واجهتك في static/index.html. زر 💬 للمحادثة سيظهر تلقائياً.</p></body></html>"


@app.get("/", response_class=HTMLResponse)
def home():
    f = BASE / "static" / "index.html"
    html = f.read_text("utf-8") if f.exists() else FALLBACK
    tag = '<script src="/static/addon.js" defer></script>'
    return html.replace("</body>", tag + "</body>", 1) if "</body>" in html else html + tag


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=int(os.getenv("PORT", "8000")))
