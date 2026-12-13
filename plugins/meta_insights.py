"""Hourly collector: pulls engagement of recent Facebook/Instagram posts into store['metrics']
so the research agent can answer 'what is most requested'."""
from core.http import call
from core.store import secret, store

G = "https://graph.facebook.com/v19.0"


async def collect():
    tok = secret("META_ACCESS_TOKEN")
    if not tok:
        return
    keep = [m for m in store.get("metrics", []) if m["platform"] not in ("facebook", "instagram")]
    page, ig = secret("FB_PAGE_ID"), secret("IG_BUSINESS_ID")
    if page:
        code, j = await call("GET", f"{G}/{page}/posts", params={"fields": "message,created_time,shares,reactions.summary(true).limit(0),comments.summary(true).limit(0)", "limit": 50, "access_token": tok})
        for x in (j or {}).get("data", []) if code == 200 else []:
            keep.append({"platform": "facebook", "id": x["id"], "text": x.get("message", ""), "ts": x.get("created_time", "")[:10],
                         "reactions": x.get("reactions", {}).get("summary", {}).get("total_count", 0),
                         "comments": x.get("comments", {}).get("summary", {}).get("total_count", 0),
                         "shares": x.get("shares", {}).get("count", 0)})
    if ig:
        code, j = await call("GET", f"{G}/{ig}/media", params={"fields": "caption,timestamp,like_count,comments_count", "limit": 50, "access_token": tok})
        for x in (j or {}).get("data", []) if code == 200 else []:
            keep.append({"platform": "instagram", "id": x["id"], "text": x.get("caption", ""), "ts": x.get("timestamp", "")[:10],
                         "reactions": x.get("like_count", 0), "comments": x.get("comments_count", 0), "shares": 0})
    await store.set("metrics", keep)


def register(r):
    r.job("meta_insights", every_minutes=60, run=collect)
