import random
import uuid
from datetime import datetime, timedelta, timezone

from .config import settings
from .store import store

TZ = timezone(timedelta(hours=settings.tz_hours))
DEFAULTS = {"stage": "aud", "auto_publish": True, "platforms": [], "topic": "", "focus_product": "",
            "times": {"am": "09:00", "pm": "20:00"}}
MONTHS = ["يناير", "فبراير", "مارس", "أبريل", "مايو", "يونيو", "يوليو", "أغسطس", "سبتمبر", "أكتوبر", "نوفمبر", "ديسمبر"]
THEMES = {
    "aud": ["أسئلة تفاعلية", "نصائح أناقة", "يوميات وتجارب", "استطلاعات رأي", "هدايا وأفكار", "جمال وهدوء", "شكر ومجتمع"],
    "com": ["تشكيلة جديدة", "عرض خاص", "التغليف والهدايا", "التوصيل السريع", "الأكثر طلباً", "آراء العميلات", "آخر الكميات"],
}
TEXTS = {
    "aud": {
        "am": ["صباح الخير لبنات صنعاء ✨ كيف تبدأين يومك عادةً؟ كوب قهوة هادئ أم ترتيب سريع قبل الخروج؟ شاركينا 👇",
               "صباح الذوق والجمال 🌸 ما أكثر تفصيلة تمنحك راحة ونفسية حلوة في بداية اليوم؟",
               "إطلالة الصباح في صنعاء ✨ تفضّلين الألوان الهادئة أم المشرقة؟"],
        "pm": ["مساء الهدوء والأناقة 🌙 إذا اخترتِ هدية لشخص قريب منك، إيش أهم شيء فيها: الفكرة أم التغليف أم التوقيت؟ 🎁",
               "سؤال المساء 💬 كيف تختارين إطلالتك للمناسبات العائلية؟ من بدري أم في آخر لحظة؟",
               "شكراً لكل من تشاركنا يومها 🌷 مجتمعنا يكبر بذوقكم وحضوركم."]},
    "com": {
        "am": ["وصلت التشكيلة الجديدة ✨ إكسسوارات بتصاميم فاخرة وثبات عالي للون. احجزي قطعتك الآن 💌",
               "عرض خاص لبنات صنعاء 🎁 تغليف هدايا أنيق وتوصيل سريع داخل صنعاء 🚚",
               "تألقي في مناسباتك القادمة بأرقى أطقم الإكسسوارات النسائية 👑 كمية محدودة."],
        "pm": ["آخر ساعات العرض ⏳ أجمل الأساور والسلاسل متوفرة مع توصيل سريع لأحياء صنعاء 🚚✨",
               "تبحثين عن هدية مميزة؟ 🎁 أطقم جاهزة للإهداء بتغليف راقٍ 💛",
               "القطع الأكثر طلباً هذا الأسبوع متوفرة الآن ✨ اطلبي عبر الرسائل قبل نفاد الكمية."]},
}
VIS = {"aud": ["بطاقة هادئة بخلفية دافئة وعبارة بخط عربي أنيق", "تصميم سؤال تفاعلي بألوان ناعمة ولمسات ذهبية",
               "استطلاع رأي أنيق من شريحتين"],
       "com": ["تصوير مقرب لقطعة ذهبية على قماش مخملي أسود", "علبة هدايا فاخرة مفتوحة على سطح رخامي",
               "بطاقة عرض ذهبية داكنة تبرز السعر والتوصيل"]}
HT = {"aud": ["#بنات_صنعاء #صنعاء #ذوق_وأناقة #مجتمع_نسائي", "#صباح_الخير #بنات_اليمن #أناقة #تفاعل"],
      "com": ["#اكسسوارات_صنعاء #بنات_صنعاء #أناقة_نسائية #هدايا_صنعاء", "#صنعاء #اكسسوارات_نسائية #تسوق_صنعاء"]}


def now():
    return datetime.now(TZ)


def get_settings():
    return {**DEFAULTS, **(store.get("settings") or {})}


async def save_settings(**kw):
    s = get_settings()
    s.update(kw)
    await store.set("settings", s)
    return s


def media_pool():
    urls = [u for p in store.get("products", []) for u in p.get("images", [])]
    return urls + list(store.get("media", []))


def focus_product():
    prods = store.get("products", [])
    fid = get_settings()["focus_product"]
    return next((p for p in prods if p["id"] == fid), prods[-1] if prods else None)


def compose(stage, period, topic, product):
    base = random.choice(TEXTS[stage][period])
    if stage == "com" and product:
        base = f"{product['name']} ✨\n{product.get('desc', '')[:140]}"
        if product.get("price"):
            base += f"\nالسعر: {product['price']}"
        base += "\nللطلب راسلينا 💌 التوصيل داخل صنعاء 🚚"
    if topic:
        base += f"\n✨ {topic}"
    return base + "\n" + random.choice(HT[stage])


def new_post(d, period, stage, theme, topic, product, img):
    return {"id": f"{d}-{period}-{uuid.uuid4().hex[:4]}", "date": d.isoformat(), "period": period,
            "time": get_settings()["times"][period], "theme": theme,
            "text": compose(stage, period, topic, product),
            "visual": "الصورة المرفقة" if img else random.choice(VIS[stage]),
            "image_url": img, "product_id": product["id"] if product and stage == "com" else None,
            "platforms": [], "status": "scheduled", "results": {}}


async def generate(days, start=None, stage=None, topic=None, replace=False):
    st = get_settings()
    stage = stage or st["stage"]
    topic = st["topic"] if topic is None else topic
    start = start or now().date()
    posts = store.get("posts", [])
    rng = {(start + timedelta(i)).isoformat() for i in range(days)}
    if replace:
        posts = [p for p in posts if not (p["date"] in rng and p["status"] in ("scheduled", "retry"))]
    have = {(p["date"], p["period"]) for p in posts}
    pool, prod, n = media_pool(), focus_product(), 0
    cur = now()
    for i in range(days):
        d = start + timedelta(i)
        for k, period in enumerate(("am", "pm")):
            if (d.isoformat(), period) in have:
                continue
            if d == cur.date() and st["times"][period] <= cur.strftime("%H:%M"):
                continue
            img = pool[(d.toordinal() * 2 + k) % len(pool)] if pool else None
            theme = THEMES[stage][d.toordinal() % len(THEMES[stage])]
            posts.append(new_post(d, period, stage, theme, topic, prod, img))
            n += 1
    if n or replace:
        posts.sort(key=lambda p: (p["date"], p["time"]))
        await store.set("posts", posts)
    return n


def outline(horizon, stage, start):
    th = THEMES[stage]
    if horizon == "week":
        return [{"label": (start + timedelta(i)).isoformat(), "theme": th[(start + timedelta(i)).toordinal() % len(th)]} for i in range(7)]
    if horizon == "month":
        return [{"label": f"الأسبوع {i + 1}", "theme": th[(start.toordinal() // 7 + i) % len(th)]} for i in range(4)]
    return [{"label": MONTHS[(start.month - 1 + i) % 12], "theme": th[(start.month + i) % len(th)]} for i in range(12)]


async def make_plan(horizon, stage=None, topic=None):
    horizon = horizon if horizon in ("week", "month", "year") else "week"
    st = get_settings()
    stage = stage or st["stage"]
    topic = st["topic"] if topic is None else topic
    start = now().date()
    plan = {"horizon": horizon, "stage": stage, "topic": topic, "start": start.isoformat(),
            "outline": outline(horizon, stage, start)}
    await store.set("plan", plan)
    await save_settings(stage=stage, topic=topic)
    n = await generate({"week": 7, "month": 30, "year": 90}[horizon], start, stage, topic, replace=True)
    return {"plan": plan, "created": n}


async def ensure_horizon():
    """Keeps the next 14 days filled for as long as a plan exists (this is the 'never empty' loop)."""
    plan = store.get("plan")
    if not plan:
        return 0
    n = await generate(14, stage=plan["stage"], topic=plan["topic"])
    posts = store.get("posts", [])
    old = (now().date() - timedelta(days=45)).isoformat()
    kept = [p for p in posts if p["date"] >= old]
    if len(kept) != len(posts):
        await store.set("posts", kept)
    return n


async def promote(prod, n=2):
    """Replace the next n upcoming generic slots with posts about this product."""
    st = get_settings()
    posts = store.get("posts", [])
    cur = now()
    slots = []
    for i in range(0, 5):
        d = cur.date() + timedelta(i)
        for period in ("am", "pm"):
            if d == cur.date() and st["times"][period] <= cur.strftime("%H:%M"):
                continue
            slots.append((d, period))
    made = []
    for j, (d, period) in enumerate(slots[:n]):
        posts = [p for p in posts if not (p["date"] == d.isoformat() and p["period"] == period and p["status"] == "scheduled")]
        img = prod["images"][j % len(prod["images"])] if prod.get("images") else None
        p = new_post(d, period, "com", "منتج جديد", "", prod, img)
        posts.append(p)
        made.append(p)
    posts.sort(key=lambda p: (p["date"], p["time"]))
    await store.set("posts", posts)
    return made
