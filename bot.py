"""موجّه تحديثات تليجرام: أوامر + أزرار. يقبل المشرف (ADMIN_CHAT_ID) فقط."""
import config
import guardian
import pipeline
import tg
from db import store

HELP = """🤖 نظام الوكلاء — الأوامر
/new <موضوع> — بدء جلسة جديدة
/resume — متابعة الجلسة المفتوحة
/cancel — إلغاء الجلسة
/status أو /quota — الرصيد والتوقعات
/keys — المفاتيح المحفوظة
/addkey <anthropic|fal|replicate> <اسم> <المفتاح>
/switchkey <المزود> <اسم>
/delkey <اسم>
/dryrun on|off — وضع المسودة
/mode PROMPT_ONLY|IMAGE_ONLY|VIDEO
/provider fal|replicate
/identity [نص] — عرض/تعديل هوية العلامة
/plan — الخطة طويلة المدى"""


def cmd_start(arg, m):
    tg.send(HELP)


def cmd_new(arg, m):
    if not arg:
        tg.send("اكتب الموضوع: /new عرض فلافل الجمعة")
        return
    pipeline.start(arg)


def cmd_status(arg, m):
    s = store.session_latest()
    extra = f"\n\n🗂 الجلسة الأخيرة: {s['id']} — {s['topic']} — {s['stage']}/{s['status']}" if s else ""
    mode = store.kv_get("media_mode", config.MEDIA_MODE)
    dry = store.kv_get("dry_run", config.DRY_RUN)
    tg.send(guardian.report_text() + extra +
            f"\n\n⚙️ وضع الوسائط: {mode} | المزوّد: {guardian.provider_for('media')} | "
            f"{'مسودة' if dry else '🔴 نشر مباشر'} | قاعدة البيانات: {store.backend}")


def cmd_keys(arg, m):
    snap = guardian.snapshot()["keys"]
    if not snap:
        tg.send("لا توجد مفاتيح. /addkey <المزود> <الاسم> <المفتاح>")
        return
    tg.send("🔑 المفاتيح:\n" + "\n".join(
        f"• {'⭐ ' if k['active'] else ''}{k['provider']}/{k['alias']} {k['masked']}"
        f"{' ❌ معطّل' if k['disabled'] else ''}" for k in snap))


def cmd_addkey(arg, m):
    parts = arg.split(None, 2)
    chat, mid = m["chat"]["id"], m["message_id"]
    if len(parts) != 3 or parts[0] not in guardian.PROVIDERS:
        tg.send("الصيغة: /addkey <anthropic|fal|replicate> <اسم> <المفتاح>")
        return
    prov, alias, key = parts
    tg.delete(chat, mid)  # احذف رسالة المفتاح من المحادثة
    guardian.add_key(prov, alias, key.strip())
    if not store.kv_get("active:" + prov):
        guardian.set_active(prov, alias)
    tg.send(f"✅ أُضيف {prov}/{alias} ({guardian.mask(key)}) وحُذفت رسالتك حفاظاً على السرية.")


def cmd_switchkey(arg, m):
    parts = arg.split()
    if len(parts) != 2 or not guardian.set_active(parts[0], parts[1]):
        tg.send("الصيغة: /switchkey <المزود> <الاسم> (تأكد أن الاسم موجود في /keys)")
        return
    tg.send(f"⭐ المفتاح النشط لـ {parts[0]} الآن: {parts[1]}")


def cmd_delkey(arg, m):
    tg.send("🗑 تم الحذف." if guardian.remove_key(arg.strip())
            else "لم أجد هذا الاسم بين المفاتيح المحفوظة (مفاتيح البيئة تُحذف من إعدادات Render).")


def cmd_dryrun(arg, m):
    if arg.lower() not in ("on", "off"):
        tg.send(f"الوضع الحالي: {'مسودة' if store.kv_get('dry_run', config.DRY_RUN) else 'نشر مباشر'}\n/dryrun on|off")
        return
    store.kv_set("dry_run", arg.lower() == "on")
    tg.send("📝 وضع المسودة مفعّل." if arg.lower() == "on"
            else "🔴 النشر المباشر مفعّل — لن يُنشر شيء إلا بعد ضغطك على «نشر فعلي» ثم التأكيد.")


def cmd_mode(arg, m):
    from agents.media import MODES
    if arg.upper() not in MODES:
        tg.send("الأوضاع: " + " | ".join(MODES))
        return
    store.kv_set("media_mode", arg.upper())
    tg.send(f"✅ وضع الوسائط: {arg.upper()}")


def cmd_provider(arg, m):
    if arg.lower() not in ("fal", "replicate"):
        tg.send("/provider fal|replicate")
        return
    store.kv_set("provider", arg.lower())
    tg.send(f"✅ مزوّد الصور: {arg.lower()}")


def cmd_identity(arg, m):
    if not arg:
        tg.send("🏷 الهوية الحالية:\n" + store.kv_get("identity", config.DEFAULT_IDENTITY))
        return
    store.kv_set("identity", arg)
    tg.send("✅ حُدّثت الهوية.")


def cmd_plan(arg, m):
    plan = store.kv_get("long_term_plan")
    tg.send(("🎯 الخطة طويلة المدى:\n" + str(plan)) if plan else "لا توجد خطة محفوظة بعد (تُحفظ عند اعتماد مرحلة التسويق).")


COMMANDS = {
    "/start": cmd_start, "/help": cmd_start, "/new": cmd_new, "/status": cmd_status, "/quota": cmd_status,
    "/keys": cmd_keys, "/addkey": cmd_addkey, "/switchkey": cmd_switchkey, "/delkey": cmd_delkey,
    "/dryrun": cmd_dryrun, "/mode": cmd_mode, "/provider": cmd_provider, "/identity": cmd_identity,
    "/plan": cmd_plan,
    "/resume": lambda a, m: pipeline.resume(),
    "/cancel": lambda a, m: pipeline.cancel(),
}


def on_callback(cb):
    chat = str(cb.get("message", {}).get("chat", {}).get("id", cb["from"]["id"]))
    if chat != config.ADMIN_CHAT_ID:
        return
    tg.answer_cb(cb["id"])
    msg = cb.get("message")
    if msg:
        tg.remove_buttons(chat, msg["message_id"])  # امنع الضغط المزدوج
    parts = (cb.get("data") or "").split(":")
    if len(parts) >= 2:
        pipeline.act(parts[0], parts[1], parts[2] if len(parts) > 2 else "")


def handle_update(u):
    try:
        if "callback_query" in u:
            return on_callback(u["callback_query"])
        m = u.get("message")
        if not m:
            return
        chat = str(m["chat"]["id"])
        text = (m.get("text") or "").strip()
        if not config.ADMIN_CHAT_ID:
            if text.startswith("/start"):
                tg.send(f"معرّف محادثتك: {chat}\nضعه في ADMIN_CHAT_ID ثم أعد تشغيل الخدمة.", chat_id=chat)
            return
        if chat != config.ADMIN_CHAT_ID or not text:
            return  # تجاهل صامت لغير المشرف
        if text.startswith("/"):
            cmd, _, arg = text.partition(" ")
            fn = COMMANDS.get(cmd.split("@")[0].lower())
            return fn(arg.strip(), m) if fn else tg.send("أمر غير معروف. /help")
        pipeline.on_text(text)
    except Exception as e:
        import traceback
        traceback.print_exc()
        tg.send(f"❌ خطأ داخلي: {type(e).__name__}: {str(e)[:150]}")
