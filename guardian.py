"""وكيل إدارة الحسابات والحصص المجانية (Account & Quota Guardian).
- يتتبع الاستهلاك الفعلي لكل وكيل ولكل مفتاح في قاعدة البيانات.
- يمنع الطلب إذا كانت الحصة لا تكفي، ويتوقع نفاد/تجدد النقاط، ويبدّل المفاتيح تلقائياً.
"""
import datetime as dt
import time

import config
from db import store

AR = {
    "trends": "الترندات والبحث",
    "creative": "الأفكار والبرومبتات",
    "media": "إنتاج الوسائط",
    "marketing": "التسويق والنشر",
}
PROVIDERS = ("anthropic", "fal", "replicate")
_IGNORED_CODES = (401, 403, 404)  # لا تُحتسب من الحصة


class QuotaBlocked(Exception):
    def __init__(self, msg, wait=0.0):
        super().__init__(msg)
        self.wait = float(wait)


# ---------- أدوات عرض ----------
def fmt_dur(s):
    s = int(max(0, s))
    h, r = divmod(s, 3600)
    m, sec = divmod(r, 60)
    if h:
        return f"{h} س {m} د"
    if m >= 5:
        return f"{m} د"
    if m:
        return f"{m} د {sec} ث"
    return f"{sec} ث"


def fmt_time(ts):
    try:
        from zoneinfo import ZoneInfo
        tz = ZoneInfo(config.TIMEZONE)
    except Exception:
        tz = dt.timezone.utc
    return dt.datetime.fromtimestamp(ts, tz).strftime("%H:%M %d/%m")


def _parse_iso(s):
    return dt.datetime.fromisoformat(str(s).replace("Z", "+00:00")).timestamp()


def day_start(now=None):
    now = now or time.time()
    d = dt.datetime.fromtimestamp(now, dt.timezone.utc)
    start = d.replace(hour=config.RESET_HOUR_UTC, minute=0, second=0, microsecond=0)
    if start.timestamp() > now:
        start -= dt.timedelta(days=1)
    return start.timestamp()


def next_reset(now=None):
    return day_start(now) + 86400


def provider_for(agent):
    if agent == "media":
        return store.kv_get("provider", config.IMAGE_PROVIDER)
    return "anthropic"


def limit(provider):
    return config.LIMITS.get(provider, {"rpm": 5, "rpd": 50})


# ---------- المفاتيح ----------
def _sk(provider, alias):
    return f"{provider}/{alias}"


def all_keys(provider):
    stored = (store.kv_get("keys", {}) or {}).get(provider, {})
    return {**config.ENV_KEYS.get(provider, {}), **stored}


def mask(key):
    return "…" + key[-4:] if key and len(key) > 6 else "…"


def add_key(provider, alias, key):
    d = store.kv_get("keys", {}) or {}
    d.setdefault(provider, {})[alias] = key
    store.kv_set("keys", d)
    st = store.kv_get("keystate", {}) or {}
    st.pop(_sk(provider, alias), None)
    store.kv_set("keystate", st)


def remove_key(alias):
    d = store.kv_get("keys", {}) or {}
    found = False
    for p in d:
        if alias in d[p]:
            del d[p][alias]
            found = True
    store.kv_set("keys", d)
    return found


def set_active(provider, alias):
    if alias not in all_keys(provider):
        return False
    store.kv_set("active:" + provider, alias)
    return True


def _update_state(provider, alias, fn):
    st = store.kv_get("keystate", {}) or {}
    s = st.setdefault(_sk(provider, alias), {})
    fn(s)
    store.kv_set("keystate", st)


def cooldown(provider, alias, seconds):
    _update_state(provider, alias,
                  lambda s: s.__setitem__("cooldown_until", max(s.get("cooldown_until", 0), time.time() + seconds)))


def disable_key(provider, alias):
    _update_state(provider, alias, lambda s: s.__setitem__("disabled", True))


def note_ratelimit(provider, alias, headers):
    """يقرأ ترويسات الحدود الحقيقية من Anthropic ويحجب المفتاح حتى موعد التجدد الفعلي."""
    try:
        pairs = [
            (headers.get("anthropic-ratelimit-requests-remaining"), headers.get("anthropic-ratelimit-requests-reset")),
            (headers.get("anthropic-ratelimit-tokens-remaining"), headers.get("anthropic-ratelimit-tokens-reset")),
        ]
    except Exception:
        return

    def fn(s):
        s["rl"] = {"req_rem": pairs[0][0], "tok_rem": pairs[1][0], "at": time.time()}
        for rem, reset in pairs:
            if rem is not None and str(rem).isdigit() and int(rem) == 0 and reset:
                try:
                    s["cooldown_until"] = max(s.get("cooldown_until", 0), _parse_iso(reset))
                except Exception:
                    pass

    _update_state(provider, alias, fn)


def record(agent, provider, alias, tokens, ok, code):
    try:
        store.usage_add(agent, provider, alias, tokens, ok, code)
    except Exception as e:
        print("[guardian] تعذّر تسجيل الاستهلاك:", e)


def _rows():
    rows = store.usage_since(day_start())
    return [r for r in rows if r.get("code") not in _IGNORED_CODES]


# ---------- البوابة قبل كل طلب ----------
def acquire(agent, provider):
    """يعيد (alias, key) صالحاً أو يرفع QuotaBlocked مع وقت الانتظار."""
    now = time.time()
    rows = _rows()
    budget = config.AGENT_BUDGETS.get(agent, 9999)
    used = sum(1 for r in rows if r["agent"] == agent)
    if used >= budget:
        raise QuotaBlocked(f"ميزانية وكيل «{AR.get(agent, agent)}» اليومية انتهت ({used}/{budget}).",
                           next_reset(now) - now)

    keys = all_keys(provider)
    if not keys:
        raise QuotaBlocked(f"لا يوجد مفتاح لمزوّد {provider}. أضف واحداً: /addkey {provider} <اسم> <المفتاح>", 0)

    active = store.kv_get("active:" + provider)
    order = sorted(keys, key=lambda a: 0 if a == active else 1)
    state = store.kv_get("keystate", {}) or {}
    lim = limit(provider)
    waits = []
    for alias in order:
        st = state.get(_sk(provider, alias), {})
        if st.get("disabled"):
            continue
        cd = st.get("cooldown_until", 0) - now
        if cd > 0:
            waits.append(cd)
            continue
        mine = [r for r in rows if r["provider"] == provider and r["key_alias"] == alias]
        if len(mine) >= lim["rpd"]:
            waits.append(next_reset(now) - now)
            continue
        recent = sorted(r["ts"] for r in mine if r["ts"] > now - 60)
        if len(recent) >= lim["rpm"]:
            waits.append(recent[0] + 60 - now)
            continue
        return alias, keys[alias]

    if not waits:
        raise QuotaBlocked(f"كل مفاتيح {provider} معطّلة (غير صالحة). أضف مفتاحاً جديداً بـ /addkey", 0)
    raise QuotaBlocked(f"حصة {provider} غير كافية الآن (كل المفاتيح مستنفدة أو في فترة انتظار).", min(waits))


def preflight(agent):
    """تقييم الجاهزية قبل تشغيل الوكيل (دون استهلاك)."""
    acquire(agent, provider_for(agent))


# ---------- لقطة الحالة والتوقعات ----------
def snapshot():
    now = time.time()
    rows = _rows()
    nr = next_reset(now)
    agents = {}
    for ag, budget in config.AGENT_BUDGETS.items():
        mine = [r for r in rows if r["agent"] == ag]
        recent = [r["ts"] for r in mine if r["ts"] > now - 3 * 3600]
        rate = 0.0
        if recent:
            span = max(0.25, min(3.0, (now - min(recent)) / 3600))
            rate = len(recent) / span  # طلبات/ساعة
        remaining = max(0, budget - len(mine))
        eta = (remaining / rate * 3600) if rate > 0 else None
        agents[ag] = dict(used=len(mine), budget=budget, remaining=remaining, rate=rate, eta=eta)

    state = store.kv_get("keystate", {}) or {}
    keys = []
    for prov in PROVIDERS:
        lim = limit(prov)
        active = store.kv_get("active:" + prov)
        for alias, key in all_keys(prov).items():
            st = state.get(_sk(prov, alias), {})
            mine = [r for r in rows if r["provider"] == prov and r["key_alias"] == alias]
            recent = sorted(r["ts"] for r in mine if r["ts"] > now - 60)
            cd = max(0, st.get("cooldown_until", 0) - now)
            minute_wait = (recent[0] + 60 - now) if len(recent) >= lim["rpm"] else 0
            day_blocked = len(mine) >= lim["rpd"]
            wait = max(cd, minute_wait, (nr - now) if day_blocked else 0)
            keys.append(dict(provider=prov, alias=alias, masked=mask(key), active=(alias == active),
                             rpm_used=len(recent), rpm=lim["rpm"], rpd_used=len(mine), rpd=lim["rpd"],
                             disabled=bool(st.get("disabled")), wait=wait, day_blocked=day_blocked))
    return {"now": now, "next_reset": nr, "agents": agents, "keys": keys}


def _eta_text(a, snap):
    now, to_reset = snap["now"], snap["next_reset"] - snap["now"]
    if a["remaining"] <= 0:
        return f"نفدت ⛔ — تتجدد بعد {fmt_dur(to_reset)} (≈ {fmt_time(snap['next_reset'])})"
    if not a["eta"]:
        return "لا استهلاك حديث"
    if a["eta"] >= to_reset:
        return "تكفي حتى التجدد اليومي ✅"
    return (f"تنفد بعد ≈ {fmt_dur(a['eta'])} (≈ {fmt_time(now + a['eta'])}) "
            f"وتتجدد بعد {fmt_dur(to_reset)} (≈ {fmt_time(snap['next_reset'])})")


def report_text():
    snap = snapshot()
    to_reset = snap["next_reset"] - snap["now"]
    out = [f"📊 حالة الحصص والرصيد\n🔄 التجدد اليومي بعد {fmt_dur(to_reset)} (≈ {fmt_time(snap['next_reset'])})\n",
           "🧩 الوكلاء:"]
    for ag, a in snap["agents"].items():
        pct = int(100 * a["used"] / a["budget"]) if a["budget"] else 0
        out.append(f"• {AR.get(ag, ag)}: {a['used']}/{a['budget']} ({pct}%) — {_eta_text(a, snap)}")
    out.append("\n🔑 المفاتيح:")
    if not snap["keys"]:
        out.append("• لا توجد مفاتيح. أضف: /addkey <المزود> <الاسم> <المفتاح>")
    for k in snap["keys"]:
        flag = "⭐ " if k["active"] else ""
        line = (f"• {flag}{k['provider']}/{k['alias']} ({k['masked']}): "
                f"دقيقة {k['rpm_used']}/{k['rpm']}، يوم {k['rpd_used']}/{k['rpd']}")
        if k["disabled"]:
            line += " — ❌ معطّل (غير صالح)"
        elif k["wait"] > 0:
            line += f" — ⏳ يعود بعد {fmt_dur(k['wait'])} (≈ {fmt_time(snap['now'] + k['wait'])})"
        else:
            line += " — ✅ متاح"
        out.append(line)
    return "\n".join(out)


# ---------- التنبيهات الاستباقية ----------
def check_alerts():
    """يعيد رسائل تنبيه جديدة (مرة واحدة لكل مستوى في اليوم) + إشعار التجدد."""
    snap = snapshot()
    today = str(int(day_start()))
    sent = store.kv_get("alerts_sent", {}) or {}
    msgs = []
    if sent.get("day") != today:
        if any(t.endswith(":1.0") for t in sent.get("k", [])):
            msgs.append("🔄 تجدّدت الميزانيات اليومية للوكلاء — يمكن استئناف العمل.")
        sent = {"day": today, "k": []}

    for ag, a in snap["agents"].items():
        pct = a["used"] / a["budget"] if a["budget"] else 0
        for lvl in (0.8, 1.0):
            tag = f"{ag}:{lvl}"
            if pct >= lvl and tag not in sent["k"]:
                sent["k"].append(tag)
                head = "⛔ نفدت" if lvl >= 1 else "⚠️ اقتربت من النفاد"
                msgs.append(f"{head} نقاط وكيل «{AR.get(ag, ag)}» ({a['used']}/{a['budget']}).\n{_eta_text(a, snap)}")
    store.kv_set("alerts_sent", sent)

    was = store.kv_get("was_blocked", {}) or {}
    now_state = {}
    for k in snap["keys"]:
        kid = _sk(k["provider"], k["alias"])
        blocked = k["wait"] > 0 and not k["disabled"]
        now_state[kid] = blocked
        if was.get(kid) and not blocked:
            msgs.append(f"✅ عادت نقاط المفتاح {kid} وأصبح متاحاً.")
        if blocked and not was.get(kid) and k["wait"] > 120:
            msgs.append(f"⏳ المفتاح {kid} متوقف مؤقتاً — يعود بعد {fmt_dur(k['wait'])} (≈ {fmt_time(snap['now'] + k['wait'])}). "
                        "يمكنك تبديله: /switchkey أو إضافة بديل: /addkey")
    store.kv_set("was_blocked", now_state)
    return msgs
