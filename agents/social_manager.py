"""SocialMediaManagerAgent: وكيل واحد لإدارة ومراقبة حسابات السوشيال ميديا."""
from __future__ import annotations

import asyncio
import json
import logging
import random
from datetime import datetime, timedelta, timezone
from typing import Any, Optional
from zoneinfo import ZoneInfo

import httpx

import config

log = logging.getLogger("social_manager")

STAGES = {
    "audience_building": "المرحلة 1 — جذب الجمهور",
    "accessories_sales": "المرحلة 2 — تسويق الإكسسوارات",
}
SLOTS = {"morning": "صباحي", "evening": "مسائي"}

# ───────────────────────── قوالب مجانية (بدون API) ─────────────────────────
TEMPLATES = {
    "audience_building": {
        "morning": [
            "صباح الورد 🌸\nأناقتك تبدأ من أبسط التفاصيل: ابتسامة، ولمسة عطر، ولون يرفع مزاجك.\nما لون اليوم الذي اخترتيه؟ شاركينا بإيموجي 👇\n#أناقة #صباح_الخير #نصائح_جمال",
            "صباح النشاط ☀️\nنصيحة اليوم: لا تخرجي قبل أن تنظري للمرآة وتقولي لنفسك «أنا رائعة».\nمن توافقني؟ 💬\n#ثقة #أناقة #صباحيات",
            "يوم جديد وفرصة جديدة ✨\nجرّبي اليوم دمج لونين هادئين في إطلالتك، والنتيجة ستفاجئك.\nأخبرينا: ما تركيبتك المفضلة؟ 🎨\n#ستايل #موضة #إطلالة_اليوم",
            "صباح الخير يا جميلات 💕\nكوب قهوة، وموسيقى لطيفة، وإطلالة تشبهك... هذه هي البداية المثالية.\nماذا تشربين صباحاً؟ ☕\n#صباح_الخير #مزاج",
        ],
        "evening": [
            "مساء الهدوء 🌙\nخصصي 10 دقائق الليلة لروتين عناية بسيط: غسول لطيف وترطيب ونوم هانئ.\nما أكثر خطوة لا تتخلين عنها؟ 💆‍♀️\n#عناية #روتين_مسائي",
            "مساء الخير 🌷\nسؤال المساء: ما أجمل مجاملة سمعتيها هذا الأسبوع؟\nشاركينها معنا ليبتسم الجميع 😊\n#تفاعل #إيجابية #مساء_الخير",
            "إطلالة السهرة ✨\nقاعدة بسيطة: قطعة واحدة لافتة فقط، والباقي هادئ يكمل الصورة.\nمع أي قطعة تتألقين أكثر؟ 💬\n#أناقة #سهرة #ستايل",
            "ختام يوم لطيف 🌸\nمهما كان يومك مزدحماً، أنتِ تستحقين لحظة راحة لنفسك الليلة.\nكيف ستدلّلين نفسك اليوم؟ 🫶\n#دلال #راحة_نفسية",
        ],
    },
    "accessories_sales": {
        "morning": [
            "صباح الأناقة 💎\nأحياناً إكسسوار واحد يغيّر الإطلالة كلها: سلسلة ناعمة أو أقراط بسيطة.\nتصاميمنا بانتظارك، وللاستفسار راسلينا على الخاص 💌\n#إكسسوارات #أناقة",
            "صباحك جميل ✨\nهل جربتِ تنسيق الأساور مع الساعة؟ لمسة بسيطة وأنوثة أكثر.\nتجدين الألوان المناسبة عندنا، تفضلي بمراسلتنا 🌸\n#إكسسوارات_نسائية #ستايل",
            "ابدئي يومك بلمسة لامعة 🌟\nقطعة صغيرة تصنع فرقاً كبيراً، وتناسب الدوام والخروجات.\nاسأليني عن الأسعار والمتوفر على الخاص 🛍️\n#اكسسوارات #موضة",
        ],
        "evening": [
            "مساء الأناقة 🌙\nللسهرة القادمة: أقراط لامعة وتسريحة مرفوعة، وجاهزة للتألق.\nاكتشفي مجموعتنا بمراسلتنا على الخاص 💎\n#سهرة #إكسسوارات",
            "هدية تقول «أحبك» 🎁\nإكسسوار أنيق يصل بتغليف جميل، خيار مضمون لمن تحبين.\nراسلينا لنساعدك في الاختيار 💌\n#هدايا #إكسسوارات_نسائية",
            "مساء الخير 💕\nتنسيق اليوم: سلسلة رفيعة مع قلادة صغيرة تعطي طلة ناعمة وراقية.\nللطلب أو الاستفسار تواصلي معنا بالخاص ✨\n#ستايل #أناقة",
        ],
    },
}


# ───────────────────────── أدوات مساعدة ─────────────────────────
def _tz():
    try:
        return ZoneInfo(config.TIMEZONE)
    except Exception:
        return timezone.utc


def _now() -> datetime:
    return datetime.now(_tz())


def _parse_time(s: Optional[str]) -> Optional[datetime]:
    if not s:
        return None
    try:
        return datetime.strptime(s, "%Y-%m-%dT%H:%M:%S%z")
    except Exception:
        return None


def _sum_insight(data: dict) -> int:
    total = 0
    for item in data.get("data", []):
        for v in item.get("values", []):
            if isinstance(v.get("value"), (int, float)):
                total += v["value"]
    return int(total)


# ───────────────────────── التخزين (Supabase + ذاكرة احتياطية) ─────────────────────────
class _Store:
    """جداول Supabase: bot_state(key, value) و posts. يعمل بالذاكرة إن لم يتوفر Supabase."""

    def __init__(self):
        self._mem: dict[str, Any] = {}
        self._client = None
        if config.SUPABASE_URL and config.SUPABASE_KEY:
            try:
                from supabase import create_client
                self._client = create_client(config.SUPABASE_URL, config.SUPABASE_KEY)
            except Exception as e:
                log.warning("تعذر تهيئة Supabase، سيُستخدم التخزين المؤقت: %s", e)

    async def get(self, key: str) -> Optional[dict]:
        if self._client:
            try:
                def q():
                    return (self._client.table("bot_state").select("value")
                            .eq("key", key).limit(1).execute())
                res = await asyncio.to_thread(q)
                if res.data:
                    return res.data[0]["value"]
            except Exception as e:
                log.warning("فشل قراءة %s من Supabase: %s", key, e)
        return self._mem.get(key)

    async def set(self, key: str, value: dict) -> None:
        self._mem[key] = value
        if self._client:
            try:
                def q():
                    return (self._client.table("bot_state")
                            .upsert({"key": key, "value": value}).execute())
                await asyncio.to_thread(q)
            except Exception as e:
                log.warning("فشل حفظ %s في Supabase: %s", key, e)

    async def insert_post(self, row: dict) -> bool:
        if not self._client:
            return False
        try:
            def q():
                return self._client.table("posts").insert(row).execute()
            await asyncio.to_thread(q)
            return True
        except Exception as e:
            log.warning("فشل حفظ المنشور: %s", e)
            return False

    async def recent_posts(self, limit: int = 3) -> list[str]:
        if not self._client:
            return []
        try:
            def q():
                return (self._client.table("posts").select("content")
                        .order("created_at", desc=True).limit(limit).execute())
            res = await asyncio.to_thread(q)
            return [r["content"] for r in (res.data or [])]
        except Exception:
            return []


# ───────────────────────── نظام النقاط اليومية ─────────────────────────
class DailyPoints:
    """حصة يومية تتجدد تلقائياً عند تغيّر التاريخ (حسب config.TIMEZONE)."""

    def __init__(self, store: _Store):
        self._store = store
        self._lock = asyncio.Lock()

    @staticmethod
    def _today() -> str:
        return _now().strftime("%Y-%m-%d")

    async def _load(self) -> dict:
        state = await self._store.get("points")
        if not state or state.get("date") != self._today():
            state = {"date": self._today(), "used": 0}
        return state

    async def status(self) -> dict:
        state = await self._load()
        limit = config.DAILY_POINTS_LIMIT
        used = min(int(state["used"]), limit)
        now = _now()
        tomorrow = (now + timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0)
        mins = int((tomorrow - now).total_seconds() // 60)
        return {"limit": limit, "used": used, "remaining": max(limit - used, 0),
                "hours_left": mins // 60, "minutes_left": mins % 60}

    async def spend(self, cost: int) -> bool:
        async with self._lock:
            state = await self._load()
            if config.DAILY_POINTS_LIMIT - int(state["used"]) < cost:
                return False
            state["used"] = int(state["used"]) + cost
            await self._store.set("points", state)
            return True

    async def refund(self, cost: int) -> None:
        async with self._lock:
            state = await self._load()
            state["used"] = max(int(state["used"]) - cost, 0)
            await self._store.set("points", state)


# ───────────────────────── الوكيل ─────────────────────────
class SocialMediaManagerAgent:
    def __init__(self):
        self.store = _Store()
        self.points = DailyPoints(self.store)
        self._ai = None
        if config.ANTHROPIC_API_KEY:
            try:
                from anthropic import AsyncAnthropic
                self._ai = AsyncAnthropic(api_key=config.ANTHROPIC_API_KEY, max_retries=3)
            except Exception as e:
                log.warning("تعذر تهيئة مكتبة الذكاء الاصطناعي: %s", e)

    # ── الذكاء الاصطناعي ──
    async def _ask_ai(self, system: str, user: str, max_tokens: int = 700) -> str:
        resp = await self._ai.messages.create(
            model=config.CLAUDE_MODEL,
            max_tokens=max_tokens,
            system=system,
            messages=[{"role": "user", "content": user}],
        )
        text = "".join(b.text for b in resp.content if getattr(b, "type", "") == "text").strip()
        if not text:
            raise RuntimeError("رد فارغ من النموذج")
        return text

    # ── المرحلة ──
    async def get_stage(self) -> str:
        s = await self.store.get("stage")
        v = (s or {}).get("value", config.DEFAULT_STAGE)
        return v if v in STAGES else "audience_building"

    async def set_stage(self, stage: str) -> str:
        if stage not in STAGES:
            raise ValueError("مرحلة غير معروفة")
        await self.store.set("stage", {"value": stage})
        return stage

    @staticmethod
    def _default_slot() -> str:
        return "morning" if _now().hour < 15 else "evening"

    # ── رسائل النقاط ──
    async def _exhausted_notice(self, cost: int) -> str:
        st = await self.points.status()
        return (f"⛔ نقاطك اليومية لا تكفي لهذه العملية (تحتاج {cost}، المتبقي {st['remaining']}/{st['limit']}).\n"
                f"🔄 ستتجدد تلقائياً خلال {st['hours_left']} ساعة و{st['minutes_left']} دقيقة (غداً).\n"
                f"✅ البوت يعمل كالمعتاد، وهذه نسخة مجانية من قوالب جاهزة دون استدعاء ذكاء اصطناعي.")

    async def handle_points(self) -> str:
        st = await self.points.status()
        return (f"💎 نقاطك اليوم\n"
                f"المتبقي: {st['remaining']} / {st['limit']} (المستخدم {st['used']})\n"
                f"🔄 تتجدد خلال {st['hours_left']} ساعة و{st['minutes_left']} دقيقة "
                f"(عند منتصف الليل بتوقيت {config.TIMEZONE})\n\n"
                f"التكاليف: منشور {config.COST_POST} | تقرير وتحليل {config.COST_ANALYSIS} | "
                f"تحسين نص {config.COST_REVIEW}\n"
                f"عند نفاد النقاط يستمر البوت بقوالب مجانية.")

    # ── أ) توليد المحتوى ──
    def _template_post(self, stage: str, slot: str) -> str:
        return random.choice(TEMPLATES[stage][slot])

    async def _ai_post(self, stage: str, slot: str) -> str:
        stage_rules = {
            "audience_building": "هدف المرحلة: جذب الجمهور النسائي بمحتوى تفاعلي وأناقة ونصائح. لا تبيع شيئاً. اختم بسؤال يشجع على التعليق.",
            "accessories_sales": "هدف المرحلة: تسويق إكسسوارات نسائية بأسلوب جذاب غير مزعج: قيمة وإطلالة أولاً، ثم دعوة لطيفة واحدة للمراسلة على الخاص. بدون ضغط أو مبالغة أو وعود كاذبة.",
        }[stage]
        slot_rules = ("نبرة صباحية نشيطة ومتفائلة." if slot == "morning"
                      else "نبرة مسائية هادئة ودافئة.")
        system = (f"أنتِ مديرة محتوى لصفحة نسائية باسم «{config.BRAND_NAME}». اكتبي بالعربية البسيطة. "
                  f"{stage_rules} {slot_rules} الطول 40-90 كلمة، إيموجي باعتدال، 3-5 هاشتاغات في النهاية. "
                  f"أعيدي نص المنشور فقط دون أي شرح أو علامات اقتباس.")
        recent = await self.store.recent_posts(3)
        user = "اكتبي منشوراً جديداً."
        if recent:
            user += "\nتجنبي تكرار أفكار هذه المنشورات السابقة:\n" + "\n---\n".join(recent)
        return await self._ask_ai(system, user, max_tokens=500)

    async def generate_post(self, slot: Optional[str] = None) -> dict:
        slot = slot if slot in SLOTS else self._default_slot()
        stage = await self.get_stage()
        text, source, note = None, "template", ""

        if not self._ai:
            note = "ℹ️ مفتاح الذكاء الاصطناعي غير مضاف، استُخدم قالب مجاني."
        elif await self.points.spend(config.COST_POST):
            try:
                text = await self._ai_post(stage, slot)
                source = "ai"
            except Exception:
                log.exception("فشل توليد المنشور بالذكاء الاصطناعي")
                await self.points.refund(config.COST_POST)
                note = "⚠️ تعذر الاتصال بالذكاء الاصطناعي (لم تُخصم نقاط)، استُخدم قالب مجاني."
        else:
            note = await self._exhausted_notice(config.COST_POST)

        if text is None:
            text = self._template_post(stage, slot)

        saved = await self.store.insert_post({
            "stage": stage, "slot": slot, "content": text,
            "source": source, "status": "ready_for_buffer",
        })
        return {"text": text, "stage": stage, "slot": slot, "source": source,
                "note": note, "saved": saved}

    async def handle_post(self, arg: str = "") -> str:
        arg = (arg or "").strip().lower()
        slot = {"morning": "morning", "صباحي": "morning", "صباح": "morning",
                "evening": "evening", "مسائي": "evening", "مساء": "evening"}.get(arg)
        r = await self.generate_post(slot)
        st = await self.points.status()
        src = "ذكاء اصطناعي 🤖" if r["source"] == "ai" else "قالب مجاني 🧩"
        parts = [f"📝 منشور {SLOTS[r['slot']]} — {STAGES[r['stage']]}",
                 "━━━━━━━━━━", r["text"], "━━━━━━━━━━",
                 f"المصدر: {src}",
                 f"💎 المتبقي اليوم: {st['remaining']}/{st['limit']}",
                 "📋 انسخه للصقه في Buffer أو جدوله"
                 + (" (محفوظ في قاعدة البيانات ✅)" if r["saved"] else "")]
        if r["note"]:
            parts.insert(0, r["note"] + "\n")
        return "\n".join(parts)

    # ── ب) مراقبة Meta Graph API ──
    async def _graph_get(self, client: httpx.AsyncClient, path: str, params: dict) -> dict:
        params = {**params, "access_token": config.META_ACCESS_TOKEN}
        r = await client.get(f"https://graph.facebook.com/{config.META_API_VERSION}/{path}", params=params)
        try:
            data = r.json()
        except ValueError:
            data = {}
        if r.status_code >= 400 or "error" in data:
            raise RuntimeError((data.get("error") or {}).get("message", r.text[:200]))
        return data

    async def fetch_facebook_stats(self) -> dict:
        if not config.META_ACCESS_TOKEN or not config.FB_PAGE_ID:
            return {"available": False, "error": "META_ACCESS_TOKEN أو FB_PAGE_ID غير مضاف"}
        out = {"available": True, "name": None, "followers": None,
               "reach_7d": None, "posts": [], "warnings": []}
        since = int((datetime.now(timezone.utc) - timedelta(days=7)).timestamp())
        try:
            async with httpx.AsyncClient(timeout=25) as c:
                try:
                    page = await self._graph_get(c, config.FB_PAGE_ID,
                                                 {"fields": "name,fan_count,followers_count"})
                    out["name"] = page.get("name")
                    out["followers"] = page.get("followers_count") or page.get("fan_count")
                except Exception as e:
                    return {"available": False, "error": f"تعذر جلب بيانات الصفحة: {e}"}
                try:
                    ins = await self._graph_get(c, f"{config.FB_PAGE_ID}/insights",
                                                {"metric": config.FB_REACH_METRIC,
                                                 "period": "day", "since": since})
                    out["reach_7d"] = _sum_insight(ins)
                except Exception as e:
                    out["warnings"].append(f"الوصول غير متاح: {e}")
                try:
                    posts = await self._graph_get(c, f"{config.FB_PAGE_ID}/posts", {
                        "fields": "message,created_time,permalink_url,shares,"
                                  "reactions.summary(true).limit(0),comments.summary(true).limit(0)",
                        "limit": 10})
                    for p in posts.get("data", []):
                        eng = ((p.get("reactions") or {}).get("summary", {}).get("total_count", 0)
                               + (p.get("comments") or {}).get("summary", {}).get("total_count", 0)
                               + (p.get("shares") or {}).get("count", 0))
                        out["posts"].append({"preview": (p.get("message") or "")[:60],
                                             "time": p.get("created_time"), "engagement": eng,
                                             "link": p.get("permalink_url"), "type": "post"})
                except Exception as e:
                    out["warnings"].append(f"المنشورات غير متاحة: {e}")
        except Exception as e:
            return {"available": False, "error": str(e)}
        return out

    async def fetch_instagram_stats(self) -> dict:
        if not config.META_ACCESS_TOKEN or not config.IG_BUSINESS_ID:
            return {"available": False, "error": "META_ACCESS_TOKEN أو IG_BUSINESS_ID غير مضاف"}
        out = {"available": True, "name": None, "followers": None,
               "reach_7d": None, "posts": [], "warnings": []}
        since = int((datetime.now(timezone.utc) - timedelta(days=7)).timestamp())
        try:
            async with httpx.AsyncClient(timeout=25) as c:
                try:
                    acc = await self._graph_get(c, config.IG_BUSINESS_ID,
                                                {"fields": "username,followers_count,media_count"})
                    out["name"] = acc.get("username")
                    out["followers"] = acc.get("followers_count")
                except Exception as e:
                    return {"available": False, "error": f"تعذر جلب بيانات الحساب: {e}"}
                try:
                    ins = await self._graph_get(c, f"{config.IG_BUSINESS_ID}/insights",
                                                {"metric": config.IG_REACH_METRIC,
                                                 "period": "day", "since": since})
                    out["reach_7d"] = _sum_insight(ins)
                except Exception as e:
                    out["warnings"].append(f"الوصول غير متاح: {e}")
                try:
                    media = await self._graph_get(c, f"{config.IG_BUSINESS_ID}/media", {
                        "fields": "caption,like_count,comments_count,timestamp,permalink,media_type",
                        "limit": 10})
                    for m in media.get("data", []):
                        out["posts"].append({
                            "preview": (m.get("caption") or "")[:60],
                            "time": m.get("timestamp"),
                            "engagement": (m.get("like_count") or 0) + (m.get("comments_count") or 0),
                            "link": m.get("permalink"), "type": m.get("media_type", "")})
                except Exception as e:
                    out["warnings"].append(f"الوسائط غير متاحة: {e}")
        except Exception as e:
            return {"available": False, "error": str(e)}
        return out

    async def get_account_stats(self) -> dict:
        fb, ig = await asyncio.gather(self.fetch_facebook_stats(), self.fetch_instagram_stats())
        return {"facebook": fb, "instagram": ig}

    # ── ج) التحليل والتوصيات ──
    def _local_analysis(self, stats: dict, stage: str) -> str:
        posts, followers = [], 0
        for pl in ("facebook", "instagram"):
            s = stats.get(pl) or {}
            if s.get("available"):
                followers += s.get("followers") or 0
                posts += [{**p, "platform": pl} for p in s.get("posts", [])]
        lines = []
        if posts:
            best = max(posts, key=lambda p: p["engagement"])
            lines.append(f"• أفضل منشور ({best['platform']}): تفاعل {best['engagement']} — «{best['preview']}»")
            by_hour: dict[int, list[int]] = {}
            by_type: dict[str, list[int]] = {}
            for p in posts:
                dt = _parse_time(p.get("time"))
                if dt:
                    by_hour.setdefault(dt.astimezone(_tz()).hour, []).append(p["engagement"])
                by_type.setdefault(p.get("type") or "post", []).append(p["engagement"])
            if by_hour:
                h = max(by_hour, key=lambda k: sum(by_hour[k]) / len(by_hour[k]))
                lines.append(f"• أفضل وقت نشر تقريباً: حوالي {h:02d}:00 بتوقيت {config.TIMEZONE} (عينة صغيرة)")
            if len(by_type) > 1:
                t = max(by_type, key=lambda k: sum(by_type[k]) / len(by_type[k]))
                lines.append(f"• أعلى نوع محتوى تفاعلاً: {t}")
        else:
            lines.append("• لا توجد منشورات كافية للتحليل بعد.")
        if stage == "audience_building" and followers >= config.STAGE_SWITCH_FOLLOWERS:
            lines.append(f"• المتابعون ({followers}) تجاوزوا {config.STAGE_SWITCH_FOLLOWERS}: "
                         f"يمكنك الانتقال لمرحلة تسويق الإكسسوارات بأمر /stage.")
        elif stage == "audience_building":
            lines.append(f"• استمري في جذب الجمهور حتى {config.STAGE_SWITCH_FOLLOWERS} متابع ثم انتقلي لمرحلة البيع.")
        else:
            lines.append("• حافظي على نسبة منشورات قيمة/تفاعل بين منشورات البيع لتجنب إزعاج الجمهور.")
        return "\n".join(lines)

    async def _ai_analysis(self, stats: dict, stage: str) -> str:
        system = ("أنتَ محلل تسويق سوشيال ميديا لصفحة نسائية. حلّل الأرقام وأجب بالعربية بنص عادي بلا رموز Markdown، "
                  "بأقسام قصيرة: 1) أفضل وقت نشر 2) نوع المحتوى الأعلى تفاعلاً 3) هل حان وقت الانتقال من جذب الجمهور "
                  f"إلى بيع الإكسسوارات (العتبة المقترحة {config.STAGE_SWITCH_FOLLOWERS} متابع) 4) ثلاث خطوات عملية. "
                  "لا تختلق أرقاماً غير موجودة، وإن كانت العينة صغيرة فاذكر ذلك. الحد الأقصى 220 كلمة.")
        user = f"المرحلة الحالية: {stage}\nالبيانات:\n{json.dumps(stats, ensure_ascii=False)[:6000]}"
        return await self._ask_ai(system, user, max_tokens=800)

    @staticmethod
    def _fmt_platform(title: str, s: dict) -> str:
        if not s.get("available"):
            return f"{title}: غير متاح ({s.get('error')})"
        top = max(s["posts"], key=lambda p: p["engagement"], default=None)
        txt = (f"{title}: {s.get('name') or ''}\n"
               f"  المتابعون: {s.get('followers', 'غير متاح')} | الوصول (7 أيام): {s.get('reach_7d', 'غير متاح')}\n"
               f"  تفاعل آخر {len(s['posts'])} منشورات: {sum(p['engagement'] for p in s['posts'])}")
        if top:
            txt += f"\n  الأفضل: «{top['preview']}» ({top['engagement']} تفاعل)"
        return txt

    async def handle_report(self) -> str:
        stats = await self.get_account_stats()
        stage = await self.get_stage()
        if not any(stats[p].get("available") for p in ("facebook", "instagram")):
            return ("📊 تعذر جلب إحصائيات الحسابات.\n"
                    f"فيسبوك: {stats['facebook'].get('error')}\n"
                    f"إنستغرام: {stats['instagram'].get('error')}\n\n"
                    "⚙️ أضف META_ACCESS_TOKEN و FB_PAGE_ID و IG_BUSINESS_ID في Render > Environment "
                    "(لم تُخصم أي نقاط).")
        analysis, note = None, ""
        if not self._ai:
            note = "ℹ️ الذكاء الاصطناعي غير مفعّل، هذا تحليل محلي مجاني."
        elif await self.points.spend(config.COST_ANALYSIS):
            try:
                analysis = await self._ai_analysis(stats, stage)
            except Exception:
                log.exception("فشل التحليل بالذكاء الاصطناعي")
                await self.points.refund(config.COST_ANALYSIS)
                note = "⚠️ تعذر الاتصال بالذكاء الاصطناعي (لم تُخصم نقاط)، هذا تحليل محلي مجاني."
        else:
            note = (await self._exhausted_notice(config.COST_ANALYSIS)).split("\n✅")[0] \
                   + "\n✅ هذا تحليل محلي مجاني."
        if analysis is None:
            analysis = self._local_analysis(stats, stage)
        st = await self.points.status()
        warns = [w for p in ("facebook", "instagram")
                 for w in (stats[p].get("warnings") or [])]
        parts = ["📊 تقرير حركة الحسابات", f"المرحلة: {STAGES[stage]}", "",
                 self._fmt_platform("📘 فيسبوك", stats["facebook"]), "",
                 self._fmt_platform("📸 إنستغرام", stats["instagram"]), "",
                 "🧠 التحليل والتوصيات:", analysis, "",
                 f"💎 المتبقي اليوم: {st['remaining']}/{st['limit']}"]
        if warns:
            parts.append("\nملاحظات: " + " | ".join(warns[:3]))
        if note:
            parts.insert(0, note + "\n")
        return "\n".join(parts)

    # ── تحسين النص ──
    async def handle_improve(self, text: str) -> str:
        text = (text or "").strip()[:2000]
        if not text:
            return "✍️ اكتب النص بعد الأمر، مثال:\n/improve نص منشورك هنا"
        free_tips = ("نصائح مجانية: اجعلي أول سطر جاذباً، اختصري الجمل، أضيفي سؤالاً يشجع على التعليق، "
                     "واستخدمي 3-5 هاشتاغات فقط.")
        if not self._ai:
            return "ℹ️ الذكاء الاصطناعي غير مفعّل.\n" + free_tips
        if not await self.points.spend(config.COST_REVIEW):
            return (await self._exhausted_notice(config.COST_REVIEW)).split("\n✅")[0] + "\n✅ " + free_tips
        try:
            out = await self._ask_ai(
                "حسّني هذا المنشور بالعربية: أوضح وأجمل وأكثر تفاعلاً مع الحفاظ على المعنى والطول التقريبي. "
                "أعيدي النص المحسّن فقط.", text, max_tokens=600)
        except Exception:
            log.exception("فشل تحسين النص")
            await self.points.refund(config.COST_REVIEW)
            return "⚠️ تعذر الاتصال بالذكاء الاصطناعي (لم تُخصم نقاط).\n" + free_tips
        st = await self.points.status()
        return f"✨ النص المحسّن:\n━━━━━━━━━━\n{out}\n━━━━━━━━━━\n💎 المتبقي اليوم: {st['remaining']}/{st['limit']}"

    # ── د) أوامر تيليجرام ──
    async def handle_start(self) -> str:
        stage = await self.get_stage()
        return (f"أهلاً بك 🌸 أنا مدير حسابات «{config.BRAND_NAME}» الذكي.\n"
                f"المرحلة الحالية: {STAGES[stage]}\n\n"
                "الأوامر:\n"
                "/post — منشور جديد (صباحي أو مسائي حسب الوقت) أو /post morning | /post evening\n"
                "/report — تقرير حركة الحسابات والتحليل التسويقي\n"
                "/stage — التبديل بين جذب الجمهور وتسويق الإكسسوارات\n"
                "/points — رصيد النقاط اليومية ووقت التجدد\n"
                "/improve <نص> — تحسين نص منشور\n")

    async def handle_stage(self, arg: str = "") -> str:
        current = await self.get_stage()
        arg = (arg or "").strip()
        if arg in ("1", "audience_building"):
            new = "audience_building"
        elif arg in ("2", "accessories_sales"):
            new = "accessories_sales"
        else:
            new = "accessories_sales" if current == "audience_building" else "audience_building"
        await self.set_stage(new)
        return f"🔀 تم التبديل إلى: {STAGES[new]}\nالمنشورات القادمة ستتبع هذه المرحلة."


_agent: Optional[SocialMediaManagerAgent] = None


def get_agent() -> SocialMediaManagerAgent:
    global _agent
    if _agent is None:
        _agent = SocialMediaManagerAgent()
    return _agent
