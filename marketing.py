"""وكيل التسويق: خطة يومية/أسبوعية/طويلة المدى (النشر الفعلي في publisher.py بعد اعتمادك)."""
import config
import llm
from db import store

STAGE = "marketing"

SYSTEM = """أنت مدير تسويق رقمي. اربط الفكرة والبرومبتات بخطة قصيرة المدى وطويلة المدى، ونوّع الصيغة حسب كل منصة
(فيسبوك: منشور كتابي/تصميم، إنستغرام وتيك توك: ريلز/فيديو قصير).
أجب بـ JSON فقط، ومفاتيح daily هي أسماء المنصات المطلوبة بالضبط:
{"daily": {"<platform>": {"format": "", "caption": "", "hashtags": ["#.."], "best_time": ""}},
 "weekly": [{"day": "", "platform": "", "idea": ""}],
 "long_term": {"goals": [""], "content_pillars": [""], "milestones": ["30 يوماً: ..", "60 يوماً: ..", "90 يوماً: .."]}}
اجعل الكابشن جاهزاً للنشر بالعربية وبنبرة العلامة، دون وعود مبالغ فيها."""


def run(session, note=None):
    identity = store.kv_get("identity", config.DEFAULT_IDENTITY)
    o = session["outputs"]
    media = (o.get("media") or {}).get("data", {})
    user = (f"الهوية: {identity}\nالموضوع: {session['topic']}\nالمنصات: {', '.join(config.PLATFORMS)}\n"
            f"الفكرة والبرومبتات:\n{llm.compact(o['creative']['data'])}\n"
            f"الوسائط المتاحة: صورة={'نعم' if media.get('image_url') else 'لا'}، فيديو={'نعم' if media.get('video_url') else 'لا'}\n")
    old = store.kv_get("long_term_plan")
    if old:
        user += f"الخطة طويلة المدى الحالية (حدّثها بدل إعادة بنائها):\n{str(old)[:1500]}\n"
    user += llm.prev_block(session, STAGE, note)
    res = llm.ask("marketing", SYSTEM, user, max_tokens=2000, cache_ttl=0)
    data = res["json"]
    if not data or "daily" not in data:
        raise llm.LLMError("لم يُرجِع الوكيل خطة بنية صالحة. اضغط «تعديل» وأعد الطلب.")
    data["_model"] = res["model"]
    return data


def render(d):
    out = ["📅 منشور اليوم:"]
    for p, x in (d.get("daily") or {}).items():
        out.append(f"\n▫️ {p} ({x.get('format', '')} — {x.get('best_time', '')})\n{x.get('caption', '')}\n"
                   f"{' '.join(x.get('hashtags') or [])}")
    if d.get("weekly"):
        out.append("\n🗓 الأسبوع:")
        out += [f"• {w.get('day', '')} — {w.get('platform', '')}: {w.get('idea', '')}" for w in d["weekly"][:7]]
    lt = d.get("long_term") or {}
    if lt:
        out.append("\n🎯 طويلة المدى:")
        out += ["• هدف: " + g for g in lt.get("goals", [])[:4]]
        out += ["• محور: " + g for g in lt.get("content_pillars", [])[:4]]
        out += ["• " + g for g in lt.get("milestones", [])[:3]]
    return "\n".join(out)
