from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
import os, json, requests

OPENAI_KEY = os.getenv("OPENAI_API_KEY")
SERVER_SECRET = os.getenv("TV_SECRET", "CHANGE_ME")
TG_BOT = os.getenv("TG_BOT")  # optional
TG_CHAT = os.getenv("TG_CHAT")  # optional

app = FastAPI(title="TV → AI Endpoint")

class TVPayload(BaseModel):
    secret: str = Field(...)
    symbol: str
    tf: str
    time: str
    price: float
    rsi: float
    atrPct: float
    ema20: float
    ema50: float
    ema200: float
    trend: str
    lastPH: float
    lastPL: float

def build_prompt(d: TVPayload) -> str:
    return f"""
You are a trading assistant. Objective: propose ONE trade or 'no-trade'.
Strict risk policy:
- Trade with trend (ema50 vs ema200). If trend='flat' -> prefer 'no-trade' unless strong confluence.
- Prefer pullback entries near ema20; avoid entries >1 ATR away from ema20.
- SL beyond structure: for LONG below lastPL; for SHORT above lastPH; and >=1.2*ATR from entry if structure too tight.
- TP1=1R, TP2=2R (set TP1 first; when TP1 hits, move SL to breakeven). Risk <=1% per trade.
- Volatility filter: if ATR% < 0.20 and 45<=RSI<=55 -> 'no-trade'.
Output strict JSON only: {{"decision":"long|short|no-trade","entry":float,"sl":float,"tp1":float,"tp2":float,"reason":"short"}}.
Context: {d.symbol} {d.tf}, price={d.price:.4f}, rsi={d.rsi:.2f}, atr%={d.atrPct:.2f}, ema20={d.ema20:.4f}, ema50={d.ema50:.4f}, ema200={d.ema200:.4f}, trend={d.trend}, lastPH={d.lastPH:.4f}, lastPL={d.lastPL:.4f}.
"""

def call_openai(prompt: str) -> dict:
    if not OPENAI_KEY:
        raise RuntimeError("OPENAI_API_KEY not set")
    resp = requests.post(
        "https://api.openai.com/v1/chat/completions",
        headers={"Authorization": f"Bearer {OPENAI_KEY}"},
        json={
            "model": "gpt-5-thinking",
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.2
        },
        timeout=60
    )
    resp.raise_for_status()
    txt = resp.json()["choices"][0]["message"]["content"]
    return json.loads(txt)

def notify_telegram(text: str):
    if not (TG_BOT and TG_CHAT):
        return
    try:
        requests.get(
            f"https://api.telegram.org/bot{TG_BOT}/sendMessage",
            params={"chat_id": TG_CHAT, "text": text},
            timeout=15
        )
    except Exception:
        pass

@app.post("/tv")
def tv(d: TVPayload):
    if d.secret != SERVER_SECRET:
        raise HTTPException(403, "Forbidden (bad secret)")
    try:
        rec = call_openai(build_prompt(d))
    except Exception as e:
        raise HTTPException(500, f"AI error: {e}")
    msg = (f"{d.symbol} {d.tf}\n"
           f"Decision: {rec.get('decision')}\n"
           f"Entry: {rec.get('entry')}\nSL: {rec.get('sl')} "
           f"| TP1: {rec.get('tp1')} | TP2: {rec.get('tp2')}\n"
           f"Reason: {rec.get('reason')}")
    notify_telegram(msg)
    return rec

@app.get("/")
def health():
    return {"ok": True}
