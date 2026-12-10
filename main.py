import os, random
from datetime import date
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

app = FastAPI(title="5 AI Agents Studio")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

LIMIT = int(os.getenv("DAILY_POINTS_LIMIT", "100"))
COST = int(os.getenv("POINT_COST", "2"))
_state = {"day": date.today(), "used": 0}  # in-memory; use Supabase for persistence

TEMPLATES = {
    "am": ["صباح الخير! ما أكثر شيء يؤخر مشروعك؟", "نصيحة الصباح: ابدأ بأصعب مهمة أولاً."],
    "pm": ["مساء الخير، ما الذي تعلمته اليوم؟", "شكراً لكل من تفاعل اليوم."],
}
AGENTS = {"strategist", "copywriter", "creative", "scheduler", "analytics"}


class GenReq(BaseModel):
    agent: str
    period: str = "am"
    instructions: str = ""


def points_left() -> int:
    if _state["day"] != date.today():
        _state.update(day=date.today(), used=0)
    return max(LIMIT - _state["used"], 0)


@app.get("/health")
def health():
    return {"ok": True}


@app.get("/api/points")
def points():
    return {"left": points_left(), "limit": LIMIT}


@app.post("/api/generate")
async def generate(req: GenReq):
    if req.agent not in AGENTS:
        raise HTTPException(400, "unknown agent")
    if points_left() < COST or not os.getenv("AI_API_KEY"):
        text = random.choice(TEMPLATES.get(req.period, TEMPLATES["am"]))
        return {"text": text, "source": "local_template", "left": points_left()}
    _state["used"] += COST
    # TODO: call your free AI provider here with httpx using AI_API_KEY
    text = random.choice(TEMPLATES.get(req.period, TEMPLATES["am"]))
    return {"text": text, "source": "ai_placeholder", "left": points_left()}

from fastapi.responses import HTMLResponse


@app.get("/", response_class=HTMLResponse)
def home():
    return """
    <!doctype html>
    <html lang="ar" dir="rtl">
    <head>
      <meta charset="utf-8" />
      <meta name="viewport" content="width=device-width, initial-scale=1" />
      <title>5 AI Agents Studio</title>
      <style>
        body { font-family: sans-serif; background: #0d0f14; color: #f5f5f7; padding: 24px; }
        .card { max-width: 680px; margin: auto; background: #161922; border: 1px solid #2a2f3d; border-radius: 14px; padding: 20px; }
        select, textarea, button { width: 100%; margin-top: 10px; padding: 10px; border-radius: 8px; border: 1px solid #343b4e; background: #0f1218; color: #fff; box-sizing: border-box; }
        button { background: #d4af37; color: #111; font-weight: bold; cursor: pointer; border: none; }
        pre { background: #0b0d12; padding: 12px; border-radius: 8px; white-space: pre-wrap; }
      </style>
    </head>
    <body>
      <div class="card">
        <h2>استوديو الوكلاء الخمسة</h2>
        <p id="pts">جاري تحميل رصيد النقاط...</p>
        <label>اختر الوكيل:</label>
        <select id="agent">
          <option value="strategist">strategist</option>
          <option value="copywriter">copywriter</option>
          <option value="creative">creative</option>
          <option value="scheduler">scheduler</option>
          <option value="analytics">analytics</option>
        </select>
        <label>الفترة:</label>
        <select id="period">
          <option value="am">صباحي (am)</option>
          <option value="pm">مسائي (pm)</option>
        </select>
        <label>التعليمات:</label>
        <textarea id="instructions" rows="3" placeholder="اكتب تعليماتك هنا..."></textarea>
        <button onclick="runGen()">توليد المحتوى</button>
        <pre id="out">النتيجة ستظهر هنا...</pre>
      </div>
      <script>
        async function loadPts() {
          const r = await fetch('/api/points');
          const d = await r.json();
          document.getElementById('pts').textContent = `النقاط المتبقية: ${d.left} / ${d.limit}`;
        }
        async function runGen() {
          const body = {
            agent: document.getElementById('agent').value,
            period: document.getElementById('period').value,
            instructions: document.getElementById('instructions').value
          };
          const r = await fetch('/api/generate', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify(body)
          });
          const d = await r.json();
          document.getElementById('out').textContent = JSON.stringify(d, null, 2);
          loadPts();
        }
        loadPts();
      </script>
    </body>
    </html>
    """
