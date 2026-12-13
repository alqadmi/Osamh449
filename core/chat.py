import json
import random
import re
from datetime import timedelta

from . import ai, planner
from .registry import registry
from .store import store

CREATIVE = ["صورة المنتج على قماش مخملي بإضاءة دافئة", "كاروسيل من 3 شرائح تبرز التفاصيل والسعر", "بطاقة عرض ذهبية داكنة بخط عربي أنيق"]


def jparse(t):
    m = re.search(r"\{.*\}", t or "", re.S)
    try:
        return json.loads(m.group(0)) if m else None
    except Exception:
        return None


def collect(days=30):
    since = (planner.now() - timedelta(days=days)).isoformat()
    posts = [p for p in store.get("posts", []) if p["date"] >= since[:10]]
    ms = [m for m in store.get("metrics", []) if (m.get("ts") or "") >= since[:10]]
    for m in ms:
        m["score"] = m.get("reactions", 0) + 2 * m.get("comments", 0) + 3 * m.get("shares", 0)
    ms.sort(key=lambda m: -m["score"])
    prods = []
    for pr in store.get("products", []):
        key = pr["name"].lower()
        hit = [m for m in ms if key in (m.get("text") or "").lower()]
        prods.append({"name": pr["name"], "price": pr.get("price"), "posts": len(hit), "score": sum(m["score"] for m in hit)})
    prods.sort(key=lambda x: -x["score"])
    return {"days": days, "published": sum(p["status"] == "published" for p in posts),
            "scheduled": sum(p["status"] in ("scheduled", "retry") for p in posts),
            "top_posts": [{"platform": m["platform"], "text": (m.get("text") or "")[:90], "score": m["score"]} for m in ms[:5]],
            "products": prods[:5], "notes": [n["text"][:120] for n in store.get("notes", [])[-5:]]}


# ---------- built-in intents ----------
async def h_settings(msg, atts):
    if re.search(r"تجار|مبيعات|بيع|عروض", msg):
        await planner.save_settings(stage="com")
        return "حوّلت المرحلة إلى: المبيعات والعروض. المنشورات القادمة ستتبع هذه المرحلة بعد توليد خطة جديدة."
    if re.search(r"جمهور|مجتمع|تفاعل", msg):
        await planner.save_settings(stage="aud")
        return "حوّلت المرحلة إلى: بناء المجتمع وجذب الجمهور."
    if re.search(r"ايقاف|إيقاف|وقف|أوقف|اوقف", msg):
        await planner.save_settings(auto_publish=False)
        return "أوقفت النشر التلقائي. المنشورات تبقى مجدولة ولن تُنشر حتى تقول: استأنف النشر."
    await planner.save_settings(auto_publish=True)
    return "فعّلت النشر التلقائي. الخادم ينشر في المواعيد صباحاً ومساءً."


async def h_plan(msg, atts):
    h = "year" if re.search(r"سنة|سنوي|عام", msg) else "month" if re.search(r"شهر", msg) else "week"
    stage = "com" if re.search(r"تجار|مبيعات|بيع|عروض", msg) else "aud" if re.search(r"جمهور|مجتمع", msg) else None
    r = await planner.make_plan(h, stage)
    names = {"week": "أسبوعية", "month": "شهرية", "year": "سنوية"}
    first = "، ".join(f"{o['label']}: {o['theme']}" for o in r["plan"]["outline"][:4])
    return (f"جهزت خطة {names[h]} ({'المبيعات' if r['plan']['stage'] == 'com' else 'بناء الجمهور'}).\n"
            f"أنشأت {r['created']} منشوراً مجدولاً، ويستمر الخادم بملء الأيام الـ14 القادمة تلقائياً.\nالمحاور: {first}")


async def h_add_product(msg, atts):
    info = None
    if ai.available():
        info = jparse(await ai.ask('استخرج بيانات المنتج من الرسالة وأعد JSON فقط بالشكل {"name":"","price":"","desc":""}', msg, 200))
    if not info or not info.get("name"):
        price = re.search(r"(\d[\d,\.]*)\s*(ريال|دولار|\$|ر\.?[سي])?", msg)
        first = msg.split("\n")[0]
        if price:
            first = first.replace(price.group(0), "")
        name = re.sub(r"\s+", " ", re.sub(r"(أضف|اضف|إضافة|اضافة|منتج جديد|منتج|سعره|سعرها|سعر)", "", first)).strip(" :-،.")[:50]
        info = {"name": name or "منتج جديد", "price": price.group(0).strip() if price else "", "desc": msg[:200]}
    prod = {"id": f"p{len(store.get('products', [])) + 1}-{random.randint(100, 999)}", "name": info["name"],
            "price": info.get("price", ""), "desc": info.get("desc", ""), "images": list(atts),
            "created": planner.now().isoformat(timespec="seconds")}
    brief = await ai.ask("أنت وكيل الهوية البصرية. صف تصميم منشور واحد لهذا المنتج في جملتين.", f"{prod['name']} {prod['desc']}", 150)
    prod["design_brief"] = brief or random.choice(CREATIVE)
    prods = store.get("products", [])
    prods.append(prod)
    await store.set("products", prods)
    notes = store.get("notes", [])
    notes.append({"ts": prod["created"], "text": msg, "product": prod["id"]})
    await store.set("notes", notes[-200:])
    await planner.save_settings(focus_product=prod["id"])
    made = await planner.promote(prod, 2)
    lines = [f"أضفت المنتج «{prod['name']}»" + (f" بسعر {prod['price']}" if prod["price"] else "") + ".",
             f"• وكيل التصميم: استلم {len(atts)} صورة وكتب الفكرة: {prod['design_brief']}" if atts else f"• وكيل التصميم: فكرة مقترحة: {prod['design_brief']}",
             "• وكيل جمع المعلومات: سجّل البيانات في قاعدة المنتجات والملاحظات.",
             f"• وكيل الجدولة: جدول {len(made)} منشورات للمنتج في أقرب موعدين."]
    if not atts:
        lines.append("ملاحظة: بلا صورة لن تُنشر هذه المنشورات على إنستغرام وتيك توك.")
    return "\n".join(lines)


async def h_insights(msg, atts):
    days = 7 if re.search(r"أسبوع|اسبوع", msg) else 90 if re.search(r"3 اشهر|ثلاثة|ربع", msg) else 30
    d = collect(days)
    out = await ai.ask("أنت وكيل جمع المعلومات والتحليل لمتجر إكسسوارات نسائية في صنعاء. لخّص البيانات بالعربية بوضوح: من المهتم، وما أهم منتج للتركيز عليه، وتوصية واحدة. لا تخترع أرقاماً غير موجودة في البيانات.",
                       f"سؤال المستخدم: {msg}\nالبيانات: {json.dumps(d, ensure_ascii=False)}", 500)
    if out:
        return out
    if not d["top_posts"]:
        return (f"خلال {days} يوماً: نُشر {d['published']} منشوراً ومجدول {d['scheduled']}.\n"
                "لا توجد بيانات تفاعل بعد. اربط فيسبوك أو إنستغرام (META_ACCESS_TOKEN) ليجمع النظام التفاعل كل ساعة، ثم اسألني مجدداً.")
    best = d["products"][0] if d["products"] and d["products"][0]["score"] else None
    return (f"خلال {days} يوماً: نُشر {d['published']} ومجدول {d['scheduled']}.\n"
            f"أعلى منشور تفاعلاً ({d['top_posts'][0]['platform']}): {d['top_posts'][0]['text']}\n"
            + (f"أكثر منتج تفاعلاً: {best['name']} (نقاط التفاعل {best['score']})، ركّز عليه." if best else "لا يوجد منتج مرتبط بالمنشورات الأعلى تفاعلاً بعد.")
            + "\nللتحليل الأذكى فعّل AI_API_KEY.")


async def h_status(msg, atts):
    posts = store.get("posts", [])
    nxt = [p for p in posts if p["status"] in ("scheduled", "retry")][:3]
    st = planner.get_settings()
    s = f"النشر التلقائي: {'يعمل' if st['auto_publish'] else 'متوقف'}، المرحلة: {'مبيعات' if st['stage'] == 'com' else 'جمهور'}.\nالمجدول: {sum(p['status'] in ('scheduled', 'retry') for p in posts)}، المنشور: {sum(p['status'] == 'published' for p in posts)}."
    return s + "".join(f"\n• {p['date']} {p['time']}: {p['text'][:50]}" for p in nxt)


BUILTIN = {
    "settings": (["مرحلة", "ايقاف", "إيقاف", "أوقف", "اوقف", "وقف", "استئناف", "استأنف", "النشر التلقائي", "شغّل النشر", "فعل النشر"], "تغيير المرحلة أو إيقاف/تشغيل النشر", h_settings),
    "plan": (["خطة", "خطط", "جدول لل"], "توليد خطة أسبوع أو شهر أو سنة", h_plan),
    "add_product": (["منتج جديد", "أضف منتج", "اضف منتج", "إضافة منتج", "اضافة منتج", "بضاعة جديدة", "سعره", "سعرها"], "إضافة منتج بصورة وبيانات", h_add_product),
    "insights": (["ملخص", "تقرير", "استخلص", "المهتم", "مهتمين", "مطلوب", "الأكثر", "الاكثر", "اهم قطعة", "أهم قطعة", "تفاعل", "إحصائ", "احصائ", "جمع المعلومات", "التحليل"], "ملخص ما جمعه وكيل المعلومات والتفاعل", h_insights),
    "status": (["الحالة", "المجدول", "القادم", "كم منشور"], "حالة النظام والمنشورات القادمة", h_status),
}


async def classify(msg, atts):
    for name, (kws, _, _) in BUILTIN.items():
        if any(k in msg for k in kws):
            return name
    for name, it in registry.intents.items():
        if any(k in msg for k in it.keywords):
            return name
    if atts:
        return "add_product"
    if ai.available():
        names = {**{k: v[1] for k, v in BUILTIN.items()}, **{k: v.desc for k, v in registry.intents.items()}, "chat": "حديث عام"}
        out = jparse(await ai.ask("صنّف نية المستخدم. أعد JSON فقط {\"intent\":\"...\"} من هذه القائمة: " + json.dumps(names, ensure_ascii=False), msg, 60))
        if out and out.get("intent") in names:
            return out["intent"]
    return "chat"


async def handle(msg, atts):
    msg = (msg or "").strip()
    name = await classify(msg, atts)
    if name in BUILTIN:
        reply = await BUILTIN[name][2](msg, atts)
    elif name in registry.intents:
        reply = await registry.intents[name].handler(msg, atts)
    else:
        ctx = json.dumps(collect(30), ensure_ascii=False)
        hist = [h for h in store.get("chat", [])[-6:]]
        reply = await ai.ask("أنت مساعد تسويق عربي لمتجر إكسسوارات نسائية في صنعاء، ولديك فريق وكلاء. أجب باختصار وبدقة اعتماداً على البيانات المعطاة فقط.",
                             f"المحادثة السابقة: {json.dumps(hist, ensure_ascii=False)}\nالبيانات: {ctx}\nالرسالة: {msg}", 500)
        reply = reply or ("المحادثة الحرة تحتاج AI_API_KEY. الأوامر المتاحة الآن: «خطة شهر»، «أضف منتج + صورة»، «ملخص الأسبوع»، «حوّل للمرحلة التجارية»، «أوقف النشر»، «الحالة».")
    hist = store.get("chat", [])
    hist += [{"role": "user", "text": msg[:300]}, {"role": "assistant", "text": reply[:300]}]
    await store.set("chat", hist[-40:])
    return {"intent": name, "reply": reply}
