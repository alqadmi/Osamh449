"""طبقة تخزين موحّدة: Supabase (REST) مع بديل SQLite محلي للتجربة."""
import datetime as dt
import json
import sqlite3
import threading
import time

import requests

import config


def _iso(ts):
    return dt.datetime.fromtimestamp(ts, dt.timezone.utc).isoformat()


def _ts(s):
    return dt.datetime.fromisoformat(str(s).replace("Z", "+00:00")).timestamp()


class Store:
    backend = "?"

    # --- واجهة عامة ---
    def kv_get(self, key, default=None):
        d = self._get("kv", key)
        return default if d is None else d.get("v", default)

    def kv_set(self, key, value):
        self._put("kv", key, {"v": value})

    def session_save(self, s):
        s["updated"] = time.time()
        self._put("sessions", s["id"], s)

    def session_get(self, sid):
        return self._get("sessions", sid)

    def session_latest(self):
        return self._latest("sessions")

    def cache_get(self, key):
        d = self._get("cache", key)
        if d and d.get("exp", 0) > time.time():
            return d["v"]
        return None

    def cache_set(self, key, value, ttl):
        self._put("cache", key, {"v": value, "exp": time.time() + ttl})


class LocalStore(Store):
    backend = "local"

    def __init__(self, path):
        self.c = sqlite3.connect(path, check_same_thread=False)
        self.l = threading.Lock()
        with self.l:
            self.c.executescript(
                """
                create table if not exists kv(id text primary key, data text, updated_at real);
                create table if not exists sessions(id text primary key, data text, updated_at real);
                create table if not exists cache(id text primary key, data text, updated_at real);
                create table if not exists usage(id integer primary key autoincrement,
                    agent text, provider text, key_alias text, ts real, tokens integer, ok integer, code integer);
                """
            )
            self.c.commit()

    def _get(self, t, id_):
        with self.l:
            r = self.c.execute(f"select data from {t} where id=?", (id_,)).fetchone()
        return json.loads(r[0]) if r else None

    def _put(self, t, id_, data):
        with self.l:
            self.c.execute(
                f"insert into {t}(id,data,updated_at) values(?,?,?) "
                "on conflict(id) do update set data=excluded.data, updated_at=excluded.updated_at",
                (id_, json.dumps(data, ensure_ascii=False), time.time()),
            )
            self.c.commit()

    def _latest(self, t):
        with self.l:
            r = self.c.execute(f"select data from {t} order by updated_at desc limit 1").fetchone()
        return json.loads(r[0]) if r else None

    def usage_add(self, agent, provider, alias, tokens, ok, code):
        with self.l:
            self.c.execute(
                "insert into usage(agent,provider,key_alias,ts,tokens,ok,code) values(?,?,?,?,?,?,?)",
                (agent, provider, alias, time.time(), tokens, 1 if ok else 0, code),
            )
            self.c.commit()

    def usage_since(self, ts):
        with self.l:
            rows = self.c.execute(
                "select agent,provider,key_alias,ts,tokens,ok,code from usage where ts>=? order by ts", (ts,)
            ).fetchall()
        return [
            dict(agent=a, provider=p, key_alias=k, ts=t, tokens=tk, ok=bool(o), code=c)
            for a, p, k, t, tk, o, c in rows
        ]


class SupaStore(Store):
    backend = "supabase"

    def __init__(self, url, key):
        self.base = url.rstrip("/") + "/rest/v1"
        self.h = {"apikey": key, "Authorization": f"Bearer {key}", "Content-Type": "application/json"}

    def _r(self, method, path, **kw):
        extra = kw.pop("headers", {})
        last = None
        for attempt in range(3):
            try:
                r = requests.request(method, self.base + path, headers={**self.h, **extra}, timeout=20, **kw)
                if r.status_code >= 500:
                    raise RuntimeError(f"Supabase {r.status_code}")
                if not r.ok:
                    raise ValueError(f"Supabase {r.status_code}: {r.text[:200]}")
                return r.json() if r.text else None
            except ValueError:
                raise
            except Exception as e:  # شبكة/5xx: أعد المحاولة
                last = e
                time.sleep(1.5 * (attempt + 1))
        raise RuntimeError(f"Supabase غير متاح: {last}")

    def _get(self, t, id_):
        rows = self._r("GET", f"/{t}", params={"id": f"eq.{id_}", "select": "data"})
        return rows[0]["data"] if rows else None

    def _put(self, t, id_, data):
        self._r(
            "POST", f"/{t}", params={"on_conflict": "id"},
            headers={"Prefer": "resolution=merge-duplicates,return=minimal"},
            json={"id": id_, "data": data, "updated_at": _iso(time.time())},
        )

    def _latest(self, t):
        rows = self._r("GET", f"/{t}", params={"select": "data", "order": "updated_at.desc", "limit": 1})
        return rows[0]["data"] if rows else None

    def usage_add(self, agent, provider, alias, tokens, ok, code):
        self._r(
            "POST", "/usage", headers={"Prefer": "return=minimal"},
            json={"agent": agent, "provider": provider, "key_alias": alias,
                  "ts": _iso(time.time()), "tokens": tokens, "ok": ok, "code": code},
        )

    def usage_since(self, ts):
        rows = self._r(
            "GET", "/usage",
            params={"ts": f"gte.{_iso(ts)}", "select": "agent,provider,key_alias,ts,tokens,ok,code",
                    "order": "ts.asc", "limit": 5000},
        ) or []
        for r in rows:
            r["ts"] = _ts(r["ts"])
        return rows


def _make():
    if config.SUPABASE_URL and config.SUPABASE_KEY:
        try:
            s = SupaStore(config.SUPABASE_URL, config.SUPABASE_KEY)
            s._r("GET", "/kv", params={"select": "id", "limit": 1})
            print("[db] Supabase جاهز")
            return s
        except Exception as e:
            print("[db] تعذّر Supabase، سأستخدم SQLite المحلي:", e)
            s = LocalStore(config.LOCAL_DB_PATH)
            s.fallback = True
            return s
    print("[db] SQLite محلي (للتجربة فقط — يضيع على Render عند النوم/إعادة النشر)")
    return LocalStore(config.LOCAL_DB_PATH)


store = _make()
