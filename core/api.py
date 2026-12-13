import re
from typing import Literal

from fastapi import APIRouter, Depends, Header, HTTPException, Query
from pydantic import BaseModel

from . import ai, chat, media, planner, scheduler
from .points import points
from .registry import registry
from .store import secret, store

router = APIRouter()


def guard(x_api_key: str | None = Header(default=None)):
    k = secret("APP_API_KEY")
    if k and x_api_key != k:
        raise HTTPException(401, "مفتاح الوصول غير صحيح")


G = [Depends(guard)]


class ChatReq(BaseModel):
    message: str = ""
    attachments: list[str] = []


class UploadReq(BaseModel):
    filename: str
    data_base64: str
    to_library: bool = False


class PlanReq(BaseModel):
    horizon: Literal["week", "month", "year"] = "week"
    stage: Literal["aud", "com"] | None = None
    topic: str | None = None


class PlatReq(BaseModel):
    platform: str
    fields: dict[str, str] = {}


class SecretsReq(BaseModel):
    values: dict[str, str]


class SettingsReq(BaseModel):
    stage: Literal["aud", "com"] | None = None
    auto_publish: bool | None = None
    topic: str | None = None
    platforms: list[str] | None = None


@router.get("/health")
def health():
    return {"ok": True}


@router.api_route("/api/cron/tick", methods=["GET", "POST"])
async def cron_tick(key: str = Query(default="")):
    need = secret("CRON_SECRET")
    if need and key != need:
        raise HTTPException(401, "bad key")
    return await scheduler.tick()


@router.get("/api/state", dependencies=G)
def state():
    posts = store.get("posts", [])
    cnt = {}
    for p in posts:
        cnt[p["status"]] = cnt.get(p["status"], 0) + 1
    return {"points": {"left": points.left()}, "settings": planner.get_settings(), "counts": cnt,
            "next": [p for p in posts if p["status"] in ("scheduled", "retry")][:6],
            "platforms": [{"name": p.name, "label": p.label, "emoji": p.emoji, "configured": p.configured(), "needs_image": p.needs_image} for p in registry.platforms.values()],
            "agents": [{"name": a.name, "label": a.label} for a in registry.agents.values()],
            "plugins": registry.loaded, "store": store.mode, "ai": ai.available(),
            "last_tick": scheduler.STATE["last_tick"], "plan": store.get("plan"), "products": len(store.get("products", []))}


@router.post("/api/chat", dependencies=G)
async def chat_ep(req: ChatReq):
    return await chat.handle(req.message, req.attachments)


@router.post("/api/upload", dependencies=G)
async def upload(req: UploadReq):
    try:
        url = await media.save(req.filename, req.data_base64)
    except Exception as e:
        raise HTTPException(400, str(e))
    if req.to_library:
        lib = store.get("media", [])
        lib.append(url)
        await store.set("media", lib[-100:])
    return {"url": url}


@router.post("/api/plan", dependencies=G)
async def plan(req: PlanReq):
    return await planner.make_plan(req.horizon, req.stage, req.topic)


@router.get("/api/posts", dependencies=G)
def posts(status: str | None = None):
    ps = store.get("posts", [])
    return {"posts": [p for p in ps if not status or p["status"] == status]}


@router.post("/api/settings", dependencies=G)
async def settings_ep(req: SettingsReq):
    return await planner.save_settings(**{k: v for k, v in req.model_dump().items() if v is not None})


@router.get("/api/platforms", dependencies=G)
def plats():
    return [{"name": p.name, "label": p.label, "fields": p.fields, "configured": p.configured()} for p in registry.platforms.values()]


@router.post("/api/platforms/check", dependencies=G)
async def check(req: PlatReq):
    p = registry.platforms.get(req.platform)
    if not p:
        raise HTTPException(404, "منصة غير معروفة")
    ok, msg = await p.check({f: (req.fields.get(f) or secret(f)) for f in p.fields})
    return {"connected": ok, "message": msg}


@router.post("/api/secrets")
async def set_secrets(req: SecretsReq, x_api_key: str | None = Header(default=None)):
    k = secret("APP_API_KEY")
    if not k:
        raise HTTPException(403, "اضبط APP_API_KEY أولاً لتفعيل حفظ الأسرار من الواجهة")
    if x_api_key != k:
        raise HTTPException(401, "مفتاح الوصول غير صحيح")
    cur = store.get("secrets", {})
    for n, v in req.values.items():
        if re.fullmatch(r"[A-Z0-9_]{3,40}", n) and v.strip():
            cur[n] = v.strip()
    await store.set("secrets", cur)
    return {"configured": sorted(cur)}


@router.post("/api/agents/{name}/run", dependencies=G)
async def run_agent(name: str, req: ChatReq):
    a = registry.agents.get(name)
    if not a:
        raise HTTPException(404, "وكيل غير معروف")
    return {"result": await a.run(req.message, req.attachments)}
