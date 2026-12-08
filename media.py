"""وكيل إنتاج الصور والوسائط: Fal أو Replicate، مع كاش لمنع التكرار وفحص الحصة قبل كل طلب."""
import hashlib
import mimetypes
import time

import requests

import config
import guardian
import llm
from db import store
from llm import LLMError

STAGE = "media"
MODES = ("PROMPT_ONLY", "IMAGE_ONLY", "VIDEO")


def _call(provider, url, headers_fn, body, timeout=180):
    """طلب HTTP مع حارس الحصة وExponential Backoff. يعيد (response, key)."""
    attempt = 0
    while attempt < config.MAX_RETRIES:
        alias, key = guardian.acquire("media", provider)
        try:
            r = requests.post(url, headers=headers_fn(key), json=body, timeout=timeout)
        except requests.RequestException:
            guardian.record("media", provider, alias, 0, False, 0)
            attempt += 1
            time.sleep(min(2 ** attempt, 20))
            continue
        guardian.record("media", provider, alias, 0, r.ok, r.status_code)
        if r.status_code == 429:
            try:
                wait = float(r.headers.get("retry-after") or 0)
            except ValueError:
                wait = 0
            wait = wait or 5 * (2 ** attempt)
            guardian.cooldown(provider, alias, wait)
            attempt += 1
            if wait <= config.MAX_INLINE_WAIT:
                time.sleep(wait)
            continue
        if r.status_code in (401, 403):
            guardian.disable_key(provider, alias)
            attempt += 1
            continue
        if r.status_code == 404:
            raise LLMError("المسار/النموذج غير موجود (404). راجع FAL_*_MODEL أو REPLICATE_*_MODEL في البيئة.")
        if r.status_code >= 500:
            attempt += 1
            time.sleep(min(2 ** attempt, 20))
            continue
        r.raise_for_status()
        return r, key
    raise LLMError("فشل طلب الوسائط بعد عدة محاولات. أعد المحاولة لاحقاً.")


def _fal(model, body):
    r, _ = _call("fal", f"https://fal.run/{model}",
                 lambda k: {"Authorization": f"Key {k}", "Content-Type": "application/json"}, body)
    return r.json()


def _replicate(model, inp):
    r, key = _call("replicate", f"https://api.replicate.com/v1/models/{model}/predictions",
                   lambda k: {"Authorization": f"Bearer {k}", "Content-Type": "application/json", "Prefer": "wait=60"},
                   {"input": inp})
    j = r.json()
    deadline = time.time() + 150
    while j.get("status") in ("starting", "processing") and time.time() < deadline:
        time.sleep(3)
        j = requests.get(j["urls"]["get"], headers={"Authorization": f"Bearer {key}"}, timeout=30).json()
    if j.get("status") != "succeeded":
        raise LLMError(f"فشل Replicate: {str(j.get('error') or j.get('status'))[:150]}")
    out = j["output"]
    return out[0] if isinstance(out, list) else out


def generate_image(prompt):
    prov = guardian.provider_for("media")
    if prov == "replicate":
        return _replicate(config.REPLICATE_IMAGE_MODEL, {"prompt": prompt})
    j = _fal(config.FAL_IMAGE_MODEL, {"prompt": prompt, "image_size": "square_hd", "num_images": 1})
    return j["images"][0]["url"]


def generate_video(image_url, prompt):
    prov = guardian.provider_for("media")
    if prov == "replicate":
        if not config.REPLICATE_VIDEO_MODEL:
            raise LLMError("حدّد REPLICATE_VIDEO_MODEL للفيديو عبر Replicate، أو بدّل المزوّد: /provider fal")
        return _replicate(config.REPLICATE_VIDEO_MODEL, {"prompt": prompt, "start_image": image_url})
    j = _fal(config.FAL_VIDEO_MODEL, {"prompt": prompt, "image_url": image_url})
    return j["video"]["url"]


def persist(url):
    """روابط Replicate تنتهي خلال ~ساعة وإنستغرام يحتاج رابطاً عاماً: ارفعها إلى Supabase Storage إن أمكن."""
    if not (config.SUPABASE_URL and config.SUPABASE_KEY):
        return url
    try:
        r = requests.get(url, timeout=120)
        r.raise_for_status()
        ctype = r.headers.get("content-type", "application/octet-stream").split(";")[0]
        ext = mimetypes.guess_extension(ctype) or ""
        if ext in (".jpe", ".jpeg"):
            ext = ".jpg"
        path = f"{int(time.time())}_{hashlib.md5(url.encode()).hexdigest()[:8]}{ext}"
        base = f"{config.SUPABASE_URL.rstrip('/')}/storage/v1"
        h = {"apikey": config.SUPABASE_KEY, "Authorization": f"Bearer {config.SUPABASE_KEY}"}
        up_url = f"{base}/object/{config.SUPABASE_BUCKET}/{path}"
        for _ in range(2):
            up = requests.post(up_url, headers={**h, "Content-Type": ctype, "x-upsert": "true"},
                               data=r.content, timeout=120)
            if up.ok:
                return f"{base}/object/public/{config.SUPABASE_BUCKET}/{path}"
            requests.post(f"{base}/bucket", headers=h, timeout=30,
                          json={"id": config.SUPABASE_BUCKET, "name": config.SUPABASE_BUCKET, "public": True})
    except Exception as e:
        print("[media] تعذّر الرفع إلى Supabase Storage:", e)
    return url


def run(session, note=None):
    cr = session["outputs"]["creative"]["data"]
    mode = store.kv_get("media_mode", config.MEDIA_MODE)
    prompt = cr["image_prompt"] + (f"\nAdjustments: {note}" if note else "")
    out = {"mode": mode, "prompt": prompt}
    if mode == "PROMPT_ONLY":
        out["note"] = "وضع البرومبت فقط: لم يُستهلك أي رصيد. غيّر الوضع بـ /mode IMAGE_ONLY لتوليد صورة."
        return out

    ck = "media:" + llm.hash_key(mode, guardian.provider_for("media"), prompt, cr.get("video_prompt", ""))
    hit = store.cache_get(ck)
    if hit and not note:
        return {**out, **hit, "cached": True}

    out["image_url"] = persist(generate_image(prompt))
    if mode == "VIDEO":
        out["video_url"] = persist(generate_video(out["image_url"], cr.get("video_prompt") or prompt))
    store.cache_set(ck, {k: v for k, v in out.items() if k.endswith("_url")}, 7 * 86400)
    return out


def render(d):
    lines = [f"⚙️ الوضع: {d['mode']}" + (" ♻️ من الكاش" if d.get("cached") else "")]
    if d.get("note"):
        lines.append(d["note"])
    if d.get("image_url"):
        lines.append(f"🖼 {d['image_url']}")
    if d.get("video_url"):
        lines.append(f"🎬 {d['video_url']}")
    return "\n".join(lines)


def deliver(d):
    import tg
    if d.get("image_url"):
        tg.send_photo(d["image_url"], "الصورة المنتجة")
    if d.get("video_url"):
        tg.send_video(d["video_url"], "الفيديو المنتج")
