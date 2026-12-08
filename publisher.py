"""النشر: dry_run افتراضياً. النشر الفعلي يتطلب /dryrun off ثم تأكيدك على الزر."""
import time

import requests

import config


def _g(path):
    return f"https://graph.facebook.com/{config.GRAPH_VERSION}/{path}"


def _err(r):
    try:
        return r.json().get("error", {}).get("message") or str(r.json())[:200]
    except Exception:
        return r.text[:200]


def post_facebook(caption, image, video):
    if not (config.FB_PAGE_ID and config.FB_PAGE_TOKEN):
        return "⚪ فيسبوك: غير مربوط (FB_PAGE_ID / FB_PAGE_TOKEN)"
    if video:
        ep, data = f"{config.FB_PAGE_ID}/videos", {"file_url": video, "description": caption}
    elif image:
        ep, data = f"{config.FB_PAGE_ID}/photos", {"url": image, "caption": caption}
    else:
        ep, data = f"{config.FB_PAGE_ID}/feed", {"message": caption}
    data["access_token"] = config.FB_PAGE_TOKEN
    r = requests.post(_g(ep), data=data, timeout=120)
    if not r.ok:
        return f"❌ فيسبوك: {_err(r)}"
    j = r.json()
    return f"✅ فيسبوك: تم النشر (id={j.get('post_id') or j.get('id')})"


def post_instagram(caption, image, video):
    if not (config.IG_USER_ID and config.IG_TOKEN):
        return "⚪ إنستغرام: غير مربوط (IG_USER_ID / IG_TOKEN)"
    if not (image or video):
        return "⚪ إنستغرام: يتطلب صورة أو فيديو"
    d = {"caption": caption, "access_token": config.IG_TOKEN}
    if video:
        d.update(media_type="REELS", video_url=video)
    else:
        d["image_url"] = image
    r = requests.post(_g(f"{config.IG_USER_ID}/media"), data=d, timeout=60)
    if not r.ok:
        return f"❌ إنستغرام: {_err(r)}"
    cid = r.json()["id"]
    if video:
        for _ in range(18):
            st = requests.get(_g(cid), params={"fields": "status_code", "access_token": config.IG_TOKEN},
                              timeout=30).json().get("status_code")
            if st == "FINISHED":
                break
            if st == "ERROR":
                return "❌ إنستغرام: فشلت معالجة الفيديو"
            time.sleep(5)
        else:
            return "⏳ إنستغرام: الفيديو ما زال قيد المعالجة، أعد المحاولة لاحقاً"
    r2 = requests.post(_g(f"{config.IG_USER_ID}/media_publish"),
                       data={"creation_id": cid, "access_token": config.IG_TOKEN}, timeout=60)
    return f"✅ إنستغرام: تم النشر" if r2.ok else f"❌ إنستغرام: {_err(r2)}"


def post_tiktok(caption, image, video):
    if not config.TIKTOK_TOKEN:
        return "⚪ تيك توك: غير مربوط (TIKTOK_TOKEN)"
    if not video:
        return "⚪ تيك توك: يتطلب فيديو (فعّل /mode VIDEO)"
    r = requests.post(
        "https://open.tiktokapis.com/v2/post/publish/video/init/",
        headers={"Authorization": f"Bearer {config.TIKTOK_TOKEN}", "Content-Type": "application/json; charset=UTF-8"},
        json={"post_info": {"title": caption[:2000], "privacy_level": config.TIKTOK_PRIVACY},
              "source_info": {"source": "PULL_FROM_URL", "video_url": video}},
        timeout=60,
    )
    try:
        err = r.json().get("error", {})
    except Exception:
        err = {}
    if r.ok and err.get("code", "ok") == "ok":
        return f"✅ تيك توك: أُرسل للنشر ({config.TIKTOK_PRIVACY})"
    return f"❌ تيك توك: {err.get('message') or r.text[:200]}"


POSTERS = {"facebook": post_facebook, "instagram": post_instagram, "tiktok": post_tiktok}


def _caption(d):
    return ((d.get("caption") or "").strip() + "\n\n" + " ".join(d.get("hashtags") or [])).strip()


def _media(session):
    m = (session["outputs"].get("media") or {}).get("data", {})
    return m.get("image_url"), m.get("video_url")


def preview(session):
    daily = session["outputs"]["marketing"]["data"].get("daily", {})
    image, video = _media(session)
    lines = [f"الوسائط: صورة={'✅' if image else '—'} فيديو={'✅' if video else '—'}"]
    for p in config.PLATFORMS:
        c = _caption(daily.get(p) or {})
        lines.append(f"• {p}: {'جاهز (' + str(len(c)) + ' حرفاً)' if c else 'لا يوجد منشور'}")
    return "\n".join(lines)


def publish_session(session, dry):
    daily = session["outputs"]["marketing"]["data"].get("daily", {})
    image, video = _media(session)
    lines = []
    for p in config.PLATFORMS:
        caption = _caption(daily.get(p) or {})
        if not caption:
            lines.append(f"⚪ {p}: لا يوجد منشور")
            continue
        if dry:
            lines.append(f"📝 [مسودة] {p}: لن يُنشر — {len(caption)} حرفاً، صورة={'✅' if image else '—'} فيديو={'✅' if video else '—'}")
            continue
        fn = POSTERS.get(p)
        if not fn:
            lines.append(f"⚪ {p}: منصة غير مدعومة")
            continue
        try:
            lines.append(fn(caption, image, video))
        except Exception as e:
            lines.append(f"❌ {p}: {type(e).__name__}: {str(e)[:150]}")
    return "\n".join(lines)
