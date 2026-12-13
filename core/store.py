import json
import os

import httpx

from .config import settings


class Store:
    """Key-value state. Supabase table `kv` when configured, else a local JSON file."""

    def __init__(self):
        self.d = {}
        self.mode = "file"

    def _h(self):
        k = settings.supabase_key
        return {"apikey": k, "Authorization": f"Bearer {k}", "Content-Type": "application/json"}

    async def load(self):
        if settings.supabase_url and settings.supabase_key:
            try:
                async with httpx.AsyncClient(timeout=20) as c:
                    r = await c.get(f"{settings.supabase_url}/rest/v1/kv?select=key,value", headers=self._h())
                    r.raise_for_status()
                    self.d = {x["key"]: x["value"] for x in r.json()}
                    self.mode = "supabase"
                    return
            except Exception:
                pass
        f = settings.data_dir / "store.json"
        if f.exists():
            try:
                self.d = json.loads(f.read_text("utf-8"))
            except Exception:
                self.d = {}
        self.mode = "file"

    def get(self, k, default=None):
        v = self.d.get(k)
        return default if v is None else v

    async def set(self, k, v):
        self.d[k] = v
        if self.mode == "supabase":
            try:
                h = {**self._h(), "Prefer": "resolution=merge-duplicates"}
                async with httpx.AsyncClient(timeout=20) as c:
                    await c.post(f"{settings.supabase_url}/rest/v1/kv?on_conflict=key", json={"key": k, "value": v}, headers=h)
            except Exception:
                pass
        else:
            try:
                settings.data_dir.mkdir(parents=True, exist_ok=True)
                (settings.data_dir / "store.json").write_text(json.dumps(self.d, ensure_ascii=False), "utf-8")
            except Exception:
                pass


store = Store()


def secret(name: str) -> str:
    """Secret from the app store (set via /api/secrets) or environment variables."""
    v = (store.get("secrets") or {}).get(name) or os.getenv(name, "")
    return (v or "").strip()
