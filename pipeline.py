"""المنسّق: سلسلة الوكلاء + نقاط اعتماد المشرف. كل الحالة في قاعدة البيانات (تنجو من نوم Render)."""
import threading
import time
import traceback
import uuid

import config
import guardian
import llm
import publisher
import tg
from agents import creative, marketing, media, trends
from db import store
from guardian import QuotaBlocked, fmt_dur, fmt_time

STAGES = ["trends", "creative", "media", "marketing", "publish"]
LABEL = {"trends": "🔎 الترندات والبحث", "creative": "🎨 الأفكار والبرومبتات", "media": "🖼 إنتاج الوسائط",
         "marketing": "📣 التسويق", "publish": "🚀 النشر"}
MODULE = {"trends": trends, "creative": creative, "media": media, "marketing": marketing}
LOCK = threading.Lock()
OPEN_STATUSES = ("running", "awaiting_approval", "blocked", "error")


def busy_guard(fn):
    def wrapper(*a, **k):
        if not LOCK.acquire(blocking=False):
            tg.send("⏳ هناك خطوة قيد التنفيذ حالياً، انتظر انتهاءها.")
            return None
        try:
            return fn(*a, **k)
        finally:
            LOCK.release()
    return wrapper


def _btn(text, data):
    return {"text": text, "callback_data": data}


def _approval_buttons(s, stage):
    nxt = STAGES[STAGES.index(stage) + 1]
    return [[_btn(f"✅ اعتماد ← {LABEL[nxt]}", f"ok:{s['id']}:{stage}"), _btn("✏️ تعديل", f"ed:{s['id']}:{stage}")],
            [_btn("⏹ إيقاف", f"st:{s['id']}:{stage}")]]


def _retry_buttons(s, stage):
    return [[_btn("🔁 إعادة المحاولة", f"rt:{s['id']}:{stage}"), _btn("⏹ إيقاف", f"st:{s['id']}:{stage}")]]


def _run_stage(s, stage, note=None):
    s.update(stage=stage, status="running", awaiting_note=None)
    store.session_save(s)
    tg.send(f"⏳ {LABEL[stage]} يعمل…")
    try:
        guardian.preflight(stage)
        out = MODULE[stage].run(s, note)
    except QuotaBlocked as q:
        s["status"] = "blocked"
        store.session_save(s)
        msg = f"⛔ تعذّر تشغيل {LABEL[stage]}\n{q}\n"
        if q.wait:
            msg += f"⏱ تتوفر المحاولة بعد {fmt_dur(q.wait)} (≈ {fmt_time(time.time() + q.wait)})\n"
        msg += "بدائل: /addkey لمفتاح آخر، /switchkey لتبديل النشط، أو انتظر ثم «إعادة المحاولة»."
        tg.send(msg, _retry_buttons(s, stage))
        return
    except Exception as e:
        traceback.print_exc()
        s["status"] = "error"
        store.session_save(s)
        tg.send(f"❌ {LABEL[stage]}: {llm.friendly_error(e)}", _retry_buttons(s, stage))
        return

    s["outputs"][stage] = {"data": out, "ts": time.time()}
    s["status"] = "awaiting_approval"
    store.session_save(s)
    tg.send(f"{LABEL[stage]} — جاهز لمراجعتك\n\n{MODULE[stage].render(out)}", _approval_buttons(s, stage))
    if stage == "media":
        media.deliver(out)
    for m in guardian.check_alerts():
        tg.send(m)


def _present_publish(s):
    s.update(stage="publish", status="awaiting_approval")
    store.session_save(s)
    dry = store.kv_get("dry_run", config.DRY_RUN)
    state = "📝 مسودة (dry_run) — لن يُنشر شيء" if dry else "🔴 النشر المباشر مفعّل"
    rows = [[_btn("📝 تشغيل كمسودة", f"pd:{s['id']}:publish")]]
    if not dry:
        rows.append([_btn("🚀 نشر فعلي", f"pl:{s['id']}:publish")])
    rows.append([_btn("⏹ إيقاف", f"st:{s['id']}:publish")])
    tg.send(f"{LABEL['publish']}\nالوضع: {state}\n\n{publisher.preview(s)}\n\n"
            "للنشر الفعلي: /dryrun off ثم زر «نشر فعلي».", rows)


def _finish_publish(s, dry):
    tg.send("⏳ جارٍ التنفيذ…")
    result = publisher.publish_session(s, dry)
    s["status"] = "done" if not dry else "awaiting_approval"
    store.session_save(s)
    if not dry:
        hist = store.kv_get("history", []) or []
        hist.append({"topic": s["topic"], "at": time.time(), "result": result[:500]})
        store.kv_set("history", hist[-50:])
    tg.send(("📝 نتيجة المسودة:\n" if dry else "📤 نتيجة النشر:\n") + result)


# ---------- نقاط الدخول (تُستدعى من bot.py) ----------
@busy_guard
def start(topic):
    cur = store.session_latest()
    if cur and cur.get("status") in OPEN_STATUSES:
        tg.send(f"⚠️ توجد جلسة مفتوحة ({cur['id']}: {cur['topic']}). /resume للمتابعة أو /cancel لإلغائها.")
        return
    s = {"id": uuid.uuid4().hex[:8], "topic": topic, "stage": "trends", "status": "running",
         "outputs": {}, "awaiting_note": None, "created": time.time()}
    store.session_save(s)
    tg.send(f"🚀 جلسة جديدة {s['id']}\nالموضوع: {topic}")
    _run_stage(s, "trends")


@busy_guard
def act(action, sid, arg=""):
    s = store.session_get(sid)
    if not s:
        tg.send("⚠️ الجلسة غير موجودة.")
        return
    if action == "st":
        s["status"] = "stopped"
        store.session_save(s)
        tg.send("⏹ تم إيقاف الجلسة. كل مخرجاتها محفوظة. ابدأ جديدة بـ /new")
        return
    if s["status"] in ("stopped", "done"):
        tg.send("هذه الجلسة منتهية. ابدأ جديدة بـ /new")
        return
    if s["stage"] != arg:
        tg.send("⚠️ هذا الزر لمرحلة سابقة. استخدم /resume.")
        return
    if action == "ok":
        if arg == "marketing":
            store.kv_set("long_term_plan", s["outputs"]["marketing"]["data"].get("long_term"))
        nxt = STAGES[STAGES.index(arg) + 1]
        _present_publish(s) if nxt == "publish" else _run_stage(s, nxt)
    elif action == "ed":
        s["awaiting_note"] = arg
        store.session_save(s)
        tg.send(f"✏️ اكتب ملاحظاتك لمرحلة {LABEL[arg]} الآن (رسالة واحدة).")
    elif action == "rt":
        _run_stage(s, arg)
    elif action == "pd":
        _finish_publish(s, True)
    elif action == "pl":
        if store.kv_get("dry_run", config.DRY_RUN):
            tg.send("🔒 وضع المسودة مفعّل. نفّذ /dryrun off أولاً.")
            return
        tg.send("⚠️ تأكيد نهائي: سيُنشر المحتوى فعلياً على الحسابات المربوطة.",
                [[_btn("✅ نعم، انشر", f"plc:{s['id']}:publish"), _btn("↩️ رجوع", f"pd:{s['id']}:publish")]])
    elif action == "plc":
        if store.kv_get("dry_run", config.DRY_RUN):
            tg.send("🔒 وضع المسودة مفعّل. لم يُنشر شيء.")
            return
        _finish_publish(s, False)


@busy_guard
def on_text(text):
    s = store.session_latest()
    if s and s.get("awaiting_note") and s.get("status") not in ("stopped", "done"):
        _run_stage(s, s["awaiting_note"], note=text)
    else:
        tg.send("لم أفهم. ابدأ بـ /new <موضوع> أو اطلب /help")


@busy_guard
def resume():
    s = store.session_latest()
    if not s or s.get("status") not in OPEN_STATUSES:
        tg.send("لا توجد جلسة مفتوحة. ابدأ بـ /new <موضوع>")
        return
    stage = s["stage"]
    if stage == "publish":
        _present_publish(s)
    elif s["status"] == "awaiting_approval" and stage in s["outputs"]:
        tg.send(f"{LABEL[stage]} — جاهز لمراجعتك\n\n{MODULE[stage].render(s['outputs'][stage]['data'])}",
                _approval_buttons(s, stage))
    else:
        _run_stage(s, stage)


def cancel():
    s = store.session_latest()
    if s and s.get("status") in OPEN_STATUSES:
        s["status"] = "stopped"
        store.session_save(s)
        tg.send("⏹ أُلغيت الجلسة الحالية.")
    else:
        tg.send("لا توجد جلسة مفتوحة.")
