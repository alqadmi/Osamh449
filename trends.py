"""وكيل الترندات والبحث: يفصل بين ما وُجد بالبحث وما هو استنتاج."""
import datetime as dt

import config
import llm
from db import store

STAGE = "trends"

SYSTEM = """أنت وكيل أبحاث ترندات وSEO لوسائل التواصل (Google, Instagram, TikTok, Facebook).
قواعد صارمة:
- ضع في "researched" فقط ما وجدته فعلاً عبر البحث، مع رابط المصدر الحقيقي في url. لا تخترع روابط ولا أرقاماً.
- كل ما هو استنتاج أو خبرة عامة منك ضعه في "inferred" مع سبب مختصر.
- لا تدّعِ وصولاً لبيانات داخلية في المنصات لا تتيحها نتائج البحث العامة.
- كن مختصراً وعملياً. أجب بـ JSON فقط بهذه البنية:
{"summary": "", "researched": [{"trend": "", "platform": "", "evidence": "", "url": ""}],
 "inferred": [{"idea": "", "reason": ""}], "keywords": [""], "questions": [""]}
اللغة: العربية (الكلمات المفتاحية بالعربية والإنجليزية عند الحاجة)."""


def run(session, note=None):
    identity = store.kv_get("identity", config.DEFAULT_IDENTITY)
    user = (f"التاريخ: {dt.date.today().isoformat()}\nالهوية: {identity}\n"
            f"الموضوع/المنتج: {session['topic']}\nالمنصات: {', '.join(config.PLATFORMS)}\n")
    if not config.TRENDS_USE_SEARCH:
        user += "ملاحظة: البحث معطّل؛ اعتبر كل شيء استنتاجاً وضعه في inferred.\n"
    user += llm.prev_block(session, STAGE, note)
    res = llm.ask("trends", SYSTEM, user, max_tokens=1800, use_search=config.TRENDS_USE_SEARCH,
                  cache_ttl=0 if note else 6 * 3600)
    data = res["json"] or {"summary": res["text"][:1500], "researched": [], "inferred": [],
                           "keywords": [], "questions": []}
    data["_urls"], data["_model"], data["_cached"] = res["urls"], res["model"], res["cached"]
    return data


def render(d):
    out = []
    if d.get("_cached"):
        out.append("♻️ من الكاش (لم يُستهلك رصيد)")
    out.append(f"📝 {d.get('summary', '')}")
    r = d.get("researched") or []
    out.append("\n🔎 مبنيّ على بحث:" if r else "\n🔎 لا نتائج مؤكدة من البحث.")
    for x in r[:6]:
        out.append(f"• [{x.get('platform', '')}] {x.get('trend', '')} — {x.get('evidence', '')}\n  {x.get('url', '')}")
    inf = d.get("inferred") or []
    if inf:
        out.append("\n🧠 استنتاجات (غير موثّقة بمصدر):")
        for x in inf[:6]:
            out.append(f"• {x.get('idea', '')} — {x.get('reason', '')}")
    if d.get("keywords"):
        out.append("\n🏷 كلمات مفتاحية: " + "، ".join(d["keywords"][:15]))
    if d.get("questions"):
        out.append("\n❓ أسئلة شائعة:\n" + "\n".join("• " + q for q in d["questions"][:6]))
    return "\n".join(out)
