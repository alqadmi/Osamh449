import asyncio
from datetime import datetime, timedelta

from . import planner
from .registry import registry
from .store import store

_lock = asyncio.Lock()
STATE = {"last_tick": None, "last_published": 0}


def _due(p):
    return datetime.fromisoformat(f"{p['date']}T{p['time']}").replace(tzinfo=planner.TZ)


async def publish_post(p):
    st = planner.get_settings()
    names = p.get("platforms") or [n for n, pl in registry.platforms.items()
                                   if pl.configured() and (not st["platforms"] or n in st["platforms"])]
    res = {}
    for n in names:
        pl = registry.platforms.get(n)
        if not pl:
            continue
        if pl.needs_image and not p.get("image_url"):
            res[n] = {"ok": False, "msg": "يتطلب صورة", "skip": True}
            continue
        try:
            ok, msg = await pl.publish(p)
        except Exception:
            ok, msg = False, "خطأ غير متوقع في الإضافة"
        res[n] = {"ok": ok, "msg": msg}
    p["results"] = res
    p["attempts"] = p.get("attempts", 0) + 1
    if any(r["ok"] for r in res.values()):
        p["status"] = "published"
    elif res and all(r.get("skip") for r in res.values()):
        p["status"] = "skipped"
    elif not res:
        p["status"] = "no_platform"
    elif p["attempts"] >= 3:
        p["status"] = "failed"
    else:
        p["status"] = "retry"
        p["retry_at"] = (planner.now() + timedelta(minutes=10)).replace(tzinfo=None).isoformat()


async def tick():
    async with _lock:
        now = planner.now()
        out = {"published": 0, "generated": await planner.ensure_horizon()}
        if planner.get_settings()["auto_publish"]:
            posts, changed = store.get("posts", []), False
            for p in posts:
                if p["status"] not in ("scheduled", "retry") or _due(p) > now:
                    continue
                if now - _due(p) > timedelta(hours=12):
                    p["status"], changed = "missed", True
                    continue
                if p.get("retry_at") and datetime.fromisoformat(p["retry_at"]).replace(tzinfo=planner.TZ) > now:
                    continue
                await publish_post(p)
                changed = True
                out["published"] += p["status"] == "published"
            if changed:
                await store.set("posts", posts)
        for j in registry.jobs:
            if j["last"] is None or now - j["last"] >= timedelta(minutes=j["every"]):
                j["last"] = now
                try:
                    await j["run"]()
                except Exception:
                    pass
        STATE["last_tick"] = now.isoformat(timespec="seconds")
        STATE["last_published"] = out["published"]
        return out


async def loop():
    await asyncio.sleep(5)
    while True:
        try:
            await tick()
        except Exception:
            pass
        await asyncio.sleep(60)
