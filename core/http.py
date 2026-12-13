import httpx


async def call(method: str, url: str, **kw):
    """Returns (status_code, json_or_None). status 0 means network failure."""
    try:
        async with httpx.AsyncClient(timeout=30) as c:
            r = await c.request(method, url, **kw)
        try:
            j = r.json()
        except Exception:
            j = None
        return r.status_code, j
    except Exception:
        return 0, None
