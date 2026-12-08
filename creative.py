"""وكيل هندسة البرومبتات والأفكار."""
import config
import llm
from db import store

STAGE = "creative"

SYSTEM = """أنت مدير إبداعي ومهندس برومبتات. تستلم خلاصة الترندات وتبني فكرة محتوى متسقة مع هوية العلامة.
أجب بـ JSON فقط:
{"concept": "", "hook": "", "tone": "", "visual_style": "",
 "image_prompt": "برومبت صورة احترافي بالإنجليزية: الموضوع، الإضاءة، الزاوية، الخلفية، الألوان، النمط",
 "video_prompt": "وصف حركة قصيرة (3-5 ثوانٍ) بالإنجليزية للصورة",
 "social_design_prompt": "برومبت تصميم منشور سوشيال بالإنجليزية",
 "reel_script_ar": ["مشهد 1", "مشهد 2", "مشهد 3"]}
البرومبتات بالإنجليزية، وباقي الحقول بالعربية. لا تضع نصاً عربياً داخل الصورة إلا إذا طُلب."""


def run(session, note=None):
    identity = store.kv_get("identity", config.DEFAULT_IDENTITY)
    trends = session["outputs"]["trends"]["data"]
    user = (f"الهوية: {identity}\nالموضوع: {session['topic']}\n"
            f"خلاصة الترندات:\n{llm.compact(trends)}\n")
    user += llm.prev_block(session, STAGE, note)
    res = llm.ask("creative", SYSTEM, user, max_tokens=1600, cache_ttl=0 if note else 12 * 3600)
    data = res["json"]
    if not data or "image_prompt" not in data:
        raise llm.LLMError("لم يُرجِع الوكيل بنية صالحة. اضغط «تعديل» وأعد الطلب.")
    data["_model"], data["_cached"] = res["model"], res["cached"]
    return data


def render(d):
    scenes = "\n".join(f"{i + 1}. {s}" for i, s in enumerate(d.get("reel_script_ar") or []))
    cached = "♻️ من الكاش\n" if d.get("_cached") else ""
    return (f"{cached}"
            f"💡 الفكرة: {d.get('concept', '')}\n🎣 الخطّاف: {d.get('hook', '')}\n"
            f"🎭 النبرة: {d.get('tone', '')} | 🎨 النمط: {d.get('visual_style', '')}\n\n"
            f"🖼 برومبت الصورة:\n{d.get('image_prompt', '')}\n\n"
            f"🎬 برومبت الحركة:\n{d.get('video_prompt', '')}\n\n"
            f"📐 برومبت التصميم:\n{d.get('social_design_prompt', '')}\n\n"
            f"🎞 سيناريو الريلز:\n{scenes}")
