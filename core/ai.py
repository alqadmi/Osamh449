from .http import call
from .points import points
from .store import secret

PROVIDERS = {
    "gemini": ("https://generativelanguage.googleapis.com/v1beta/openai/chat/completions", "gemini-2.0-flash"),
    "groq": ("https://api.groq.com/openai/v1/chat/completions", "llama-3.3-70b-versatile"),
    "openrouter": ("https://openrouter.ai/api/v1/chat/completions", "meta-llama/llama-3.3-70b-instruct:free"),
}


def provider():
    v = (secret("AI_PROVIDER") or "gemini").lower()
    return next((k for k in PROVIDERS if k in v), None)


def available() -> bool:
    return bool(secret("AI_API_KEY")) and provider() is not None


async def ask(system: str, prompt: str, max_tokens: int = 600):
    """One AI call costing daily points. None if unavailable/out of points/failed (caller falls back)."""
    if not available() or not points.consume():
        return None
    url, model = PROVIDERS[provider()]
    body = {"model": secret("AI_MODEL") or model, "max_tokens": max_tokens,
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": prompt}]}
    code, j = await call("POST", url, json=body, headers={"Authorization": f"Bearer {secret('AI_API_KEY')}"})
    try:
        return j["choices"][0]["message"]["content"].strip() if code == 200 else None
    except Exception:
        return None
