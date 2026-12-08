"""كل الإعدادات تأتي من متغيرات البيئة — لا قيم سرية داخل الكود."""
import json
import os


def _b(name, default=False):
    return os.getenv(name, str(default)).strip().lower() in ("1", "true", "yes", "on")


def _i(name, default):
    try:
        return int(os.getenv(name, default))
    except ValueError:
        return default


def _list(name, default=""):
    return [x.strip() for x in os.getenv(name, default).split(",") if x.strip()]


def _json(name, default):
    raw = os.getenv(name)
    if not raw:
        return default
    try:
        return {**default, **json.loads(raw)}
    except Exception:
        print(f"[config] {name} غير صالح (JSON)، استُخدمت القيم الافتراضية")
        return default


def _keys(single, multi):
    """مفتاح واحد (NAME) أو عدة مفاتيح بصيغة alias:key,alias2:key2"""
    out = {}
    if os.getenv(single):
        out["env"] = os.getenv(single).strip()
    for pair in _list(multi):
        if ":" in pair:
            alias, key = pair.split(":", 1)
            out[alias.strip()] = key.strip()
    return out


# ---------- تليجرام ----------
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
ADMIN_CHAT_ID = os.getenv("ADMIN_CHAT_ID", "").strip()
WEBHOOK_SECRET = os.getenv("WEBHOOK_SECRET", "change-me-please")  # حروف/أرقام/_/- فقط
CRON_SECRET = os.getenv("CRON_SECRET", WEBHOOK_SECRET)
PUBLIC_URL = (os.getenv("PUBLIC_URL") or os.getenv("RENDER_EXTERNAL_URL") or "").rstrip("/")
TIMEZONE = os.getenv("TIMEZONE", "UTC")  # مثال: Asia/Riyadh

# ---------- قاعدة البيانات ----------
SUPABASE_URL = os.getenv("SUPABASE_URL", "").strip()
SUPABASE_KEY = os.getenv("SUPABASE_KEY", "").strip()  # service_role key (سري!)
SUPABASE_BUCKET = os.getenv("SUPABASE_BUCKET", "media")
LOCAL_DB_PATH = os.getenv("LOCAL_DB_PATH", "local_state.db")

# ---------- النماذج (قابلة للتغيير بدون لمس الكود) ----------
MODELS = {
    "trends": os.getenv("MODEL_TRENDS", "claude-haiku-5-5"),
    "creative": os.getenv("MODEL_CREATIVE", "claude-sonnet-5-5"),
    "marketing": os.getenv("MODEL_MARKETING", "claude-haiku-5-5"),
}
# بدائل تُجرَّب تلقائياً عند 404، ثم اكتشاف تلقائي عبر models.list
MODEL_FALLBACKS = _list("MODEL_FALLBACKS", "claude-haiku-4-5,claude-sonnet-4-6")

# ---------- المفاتيح (يمكن أيضاً إضافتها من تليجرام بـ /addkey) ----------
ENV_KEYS = {
    "anthropic": _keys("ANTHROPIC_API_KEY", "ANTHROPIC_API_KEYS"),
    "fal": _keys("FAL_KEY", "FAL_KEYS"),
    "replicate": _keys("REPLICATE_API_TOKEN", "REPLICATE_API_TOKENS"),
}

# ---------- الحصص (عدّلها لتطابق خطتك الفعلية) ----------
LIMITS = _json("LIMITS_JSON", {
    "anthropic": {"rpm": 5, "rpd": 150},
    "fal": {"rpm": 5, "rpd": 20},
    "replicate": {"rpm": 5, "rpd": 20},
})
# ميزانية يومية لكل وكيل (عدد الطلبات/يوم)
AGENT_BUDGETS = _json("AGENT_BUDGETS_JSON", {
    "trends": 30, "creative": 30, "media": 10, "marketing": 30,
})
RESET_HOUR_UTC = _i("QUOTA_RESET_HOUR_UTC", 0)  # ساعة التجدد اليومي بتوقيت UTC
MAX_RETRIES = _i("MAX_RETRIES", 4)
MAX_INLINE_WAIT = _i("MAX_INLINE_WAIT", 45)  # أقصى انتظار (ثوانٍ) داخل الطلب قبل الاعتذار للمشرف

# ---------- البحث والإنتاج ----------
TRENDS_USE_SEARCH = _b("TRENDS_USE_SEARCH", True)
SEARCH_MAX_USES = _i("SEARCH_MAX_USES", 3)
MEDIA_MODE = os.getenv("MEDIA_MODE", "IMAGE_ONLY").upper()  # PROMPT_ONLY | IMAGE_ONLY | VIDEO
IMAGE_PROVIDER = os.getenv("IMAGE_PROVIDER", "fal").lower()  # fal | replicate
FAL_IMAGE_MODEL = os.getenv("FAL_IMAGE_MODEL", "fal-ai/flux/schnell")
FAL_VIDEO_MODEL = os.getenv("FAL_VIDEO_MODEL", "fal-ai/kling-video/v1.6/standard/image-to-video")
REPLICATE_IMAGE_MODEL = os.getenv("REPLICATE_IMAGE_MODEL", "black-forest-labs/flux-schnell")
REPLICATE_VIDEO_MODEL = os.getenv("REPLICATE_VIDEO_MODEL", "")  # حدّده إن أردت فيديو عبر Replicate

# ---------- النشر ----------
DRY_RUN = _b("DRY_RUN", True)  # الافتراضي: مسودة فقط
PLATFORMS = _list("PLATFORMS", "facebook,instagram,tiktok")
GRAPH_VERSION = os.getenv("GRAPH_VERSION", "v23.0")
FB_PAGE_ID = os.getenv("FB_PAGE_ID", "")
FB_PAGE_TOKEN = os.getenv("FB_PAGE_TOKEN", "")
IG_USER_ID = os.getenv("IG_USER_ID", "")
IG_TOKEN = os.getenv("IG_TOKEN", "")
TIKTOK_TOKEN = os.getenv("TIKTOK_TOKEN", "")
TIKTOK_PRIVACY = os.getenv("TIKTOK_PRIVACY", "SELF_ONLY")

DEFAULT_IDENTITY = os.getenv(
    "BRAND_IDENTITY",
    "الاسم: (غير محدد) | النشاط: (غير محدد) | النبرة: ودّية ومختصرة | اللغة: العربية | الجمهور: (غير محدد). "
    "عدّلها من تليجرام بالأمر /identity",
)
