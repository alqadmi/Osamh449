"""PLUGIN TEMPLATE. Copy to plugins/my_feature.py (names starting with _ are ignored) and edit.
Nothing in app.py or core/ needs to change. Upload to GitHub; Render redeploys; it is loaded automatically.

register(r) may call any of:
  r.platform(name, label=, fields=[ENV_NAMES], check=async f->(ok,msg), publish=async post->(ok,msg), needs_image=False)
  r.agent(name, label=, desc=, run=async (message, attachments)->str)        # POST /api/agents/<name>/run
  r.intent(name, keywords=[...], handler=async (msg, attachments)->str, desc=) # reachable from the chat box
  r.job(name, every_minutes=60, run=async ()->None)                           # background job
  r.router(fastapi_APIRouter)                                                  # extra HTTP endpoints
post dict keys: id, date, time, period, text, visual, image_url, product_id, platforms, status
"""
from core.store import secret  # read keys: secret("MY_KEY")


async def hello(msg, atts):
    return "مرحباً من الإضافة!"


def register(r):
    r.intent("hello", keywords=["مرحبا إضافة"], handler=hello, desc="مثال")
