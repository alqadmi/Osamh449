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
