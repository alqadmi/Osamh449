"""غلاف Claude: كاش + Exponential Backoff عند 429 + تبديل المفاتيح + معالجة 404 للنماذج."""
import hashlib
import json
import random
import re
import time

import anthropic
import requests

import config
import guardian
from db import store
from guardian import QuotaBlocked


class LLMError(Exception):
    pass


def hash_key(*parts):
    return hashlib.sha256("||".join(parts).encode()).hexdigest()


def extract_json(text):
    text = (text or "").strip()
    m = re.search(r"```(?:json)?\s*(.*?)```", text, re.S)
    if m:
        text = m.group(1).strip()
    try:
        return json.loads(text)
    except Exception:
        pass
    s, e = text.find("{"), text.rfind("}")
    if s != -1 and e > s:
        try:
            return json.loads(text[s:e + 1])
        except Exception:
            return None
    return None


def prev_block(session, stage, note):
    """عند طلب التعديل: مرّر المخرج السابق + ملاحظة المشرف."""
    if not note:
        return ""
    prev = (session["outputs"].get(stage) or {}).get("data")
    if not prev:
        return f"ملاحظات المشرف: {note}\n"
    clean = {k: v for k, v in prev.items() if not k.startswith("_")}
    return ("المخرج السابق (عدّله حسب الملاحظات ولا تبدأ من الصفر):\n"
            f"{json.dumps(clean, ensure_ascii=False)[:6000]}\nملاحظات المشرف: {note}\n")


def compact(data, limit=3500):
    clean = {k: v for k, v in data.items() if not k.startswith("_")}
    return json.dumps(clean, ensure_ascii=False)[:limit]


def _family(model):
    for f in ("haiku", "sonnet", "opus"):
        if f in model:
            return f
    return "sonnet"


def _candidates(model):
    bad = store.kv_get("bad_models", {}) or {}
    cands = list(dict.fromkeys([model] + config.MODEL_FALLBACKS))
    good = [m for m in cands if m not in bad]
    return good or cands


def _discover(client, family, exclude):
    try:
        ids = [m.id for m in client.models.list(limit=50).data]
    except Exception:
        return None
    for m in ids:
        if family in m and m not in exclude:
            return m
    return next((m for m in ids if m not in exclude), None)


def _extract(msg):
    text, urls = [], []
    for b in msg.content:
        t = getattr(b, "type", "")
        if t == "text":
            text.append(b.text)
            for c in getattr(b, "citations", None) or []:
                u = getattr(c, "url", None)
                if u:
                    urls.append(u)
        elif t == "web_search_tool_result":
            content = getattr(b, "content", None)
            if isinstance(content, list):
                for it in content:
                    u = getattr(it, "url", None)
                    if u:
                        urls.append(u)
    return "".join(text).strip(), list(dict.fromkeys(urls))[:10]


def ask(agent, system, user, *, max_tokens=1500, use_search=False, cache_ttl=0, expect_json=True):
    """يعيد dict: text, json, urls, model, cached."""
    model = config.MODELS[agent]
    ck = hash_key(agent, model, system, user, str(use_search)) if cache_ttl else None
    if ck:
        hit = store.cache_get(ck)
        if hit is not None:
            return {**hit, "cached": True}

    models = _candidates(model)
    mi, attempt, guard = 0, 0, 0
    while attempt < config.MAX_RETRIES and guard < config.MAX_RETRIES + 6:
        guard += 1
        try:
            alias, key = guardian.acquire(agent, "anthropic")
        except QuotaBlocked as qb:
            if attempt > 0 and 0 < qb.wait <= config.MAX_INLINE_WAIT:
                time.sleep(qb.wait + 0.5)
                attempt += 1
                continue
            raise

        client = anthropic.Anthropic(api_key=key, max_retries=0, timeout=90)
        m = models[mi]
        try:
            kwargs = dict(model=m, max_tokens=max_tokens, system=system,
                          messages=[{"role": "user", "content": user}])
            if use_search:
                kwargs["tools"] = [{"type": "web_search_20250305", "name": "web_search",
                                    "max_uses": config.SEARCH_MAX_USES}]
            raw = client.messages.with_raw_response.create(**kwargs)
            msg = raw.parse()
            tokens = (msg.usage.input_tokens or 0) + (msg.usage.output_tokens or 0)
            guardian.record(agent, "anthropic", alias, tokens, True, 200)
            guardian.note_ratelimit("anthropic", alias, raw.headers)
            text, urls = _extract(msg)
            res = {"text": text, "urls": urls, "model": m, "json": extract_json(text) if expect_json else None}
            if ck and (res["json"] is not None or not expect_json):
                store.cache_set(ck, res, cache_ttl)
            return {**res, "cached": False}

        except anthropic.RateLimitError as e:  # 429
            try:
                ra = float(e.response.headers.get("retry-after", 0) or 0)
            except Exception:
                ra = 0
            wait = ra or min(5 * (2 ** attempt) + random.random(), 60)
            guardian.record(agent, "anthropic", alias, 0, False, 429)
            guardian.cooldown("anthropic", alias, wait)
            attempt += 1  # الحلقة التالية تبدّل المفتاح أو تنتظر عبر acquire

        except anthropic.NotFoundError:  # 404: نموذج غير متاح
            bad = store.kv_get("bad_models", {}) or {}
            bad[m] = time.time()
            store.kv_set("bad_models", bad)
            if mi + 1 < len(models):
                mi += 1
            else:
                found = _discover(client, _family(model), exclude=set(bad))
                if not found:
                    raise LLMError("لا يوجد نموذج متاح (404). غيّر MODEL_* في متغيرات البيئة.")
                models.append(found)
                mi = len(models) - 1

        except (anthropic.AuthenticationError, anthropic.PermissionDeniedError):
            guardian.record(agent, "anthropic", alias, 0, False, 401)
            guardian.disable_key("anthropic", alias)
            attempt += 1

        except anthropic.BadRequestError as e:
            txt = str(e).lower()
            if "credit" in txt or "balance" in txt:
                guardian.cooldown("anthropic", alias, 3600)
                attempt += 1
            else:
                raise LLMError(f"طلب غير صالح: {str(e)[:160]}")

        except (anthropic.APIStatusError, anthropic.APIConnectionError):  # 5xx / 529 / شبكة
            guardian.record(agent, "anthropic", alias, 0, False, 503)
            attempt += 1
            time.sleep(min(2 ** attempt + random.random(), 20))

    raise LLMError("فشل الطلب بعد عدة محاولات (ضغط مؤقت على الخدمة). أعد المحاولة بعد قليل.")


def friendly_error(e):
    if isinstance(e, LLMError):
        return str(e)
    if isinstance(e, anthropic.AuthenticationError):
        return "مفتاح Anthropic غير صالح. استبدله بـ /addkey"
    if isinstance(e, anthropic.RateLimitError):
        return "تجاوز حد الطلبات (429). جرّب بعد قليل."
    if isinstance(e, anthropic.NotFoundError):
        return "اسم النموذج غير متاح (404). غيّر MODEL_* في البيئة."
    if isinstance(e, (anthropic.APIConnectionError, requests.Timeout, requests.ConnectionError)):
        return "مشكلة اتصال مؤقتة. أعد المحاولة."
    if isinstance(e, requests.HTTPError):
        code = getattr(e.response, "status_code", "?")
        hint = " (قد يكون الرصيد انتهى)" if code in (402, 403) else ""
        return f"رفض المزوّد الطلب (HTTP {code}){hint}."
    return f"خطأ غير متوقع: {type(e).__name__}: {str(e)[:150]}"
