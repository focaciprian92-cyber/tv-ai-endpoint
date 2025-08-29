
# TV → AI Endpoint (FastAPI)

Workflow:
TradingView (Pine alert JSON) → /tv (FastAPI) → OpenAI → (optional) Telegram.

## Deploy rapid (Render/Railway)
- Build: `pip install -r requirements.txt`
- Start: `uvicorn main:app --host 0.0.0.0 --port $PORT`

### ENV necesare
- `OPENAI_API_KEY`
- `TV_SECRET` (trebuie sa corespunda cu `secret` din Pine)
- optional: `TG_BOT`, `TG_CHAT` (pentru notificari Telegram)

## Test local
```
pip install -r requirements.txt
uvicorn main:app --host 0.0.0.0 --port 8000
```
Apoi:
```
curl -X POST http://127.0.0.1:8000/tv -H "Content-Type: application/json" -d '{
 "secret":"CHANGE_ME",
 "symbol":"BTCUSDT",
 "tf":"15m",
 "time":"2025-08-29 12:00",
 "price":65000,
 "rsi":58,
 "atrPct":0.75,
 "ema20":64920,
 "ema50":64500,
 "ema200":62000,
 "trend":"up",
 "lastPH":65200,
 "lastPL":64550
}'
```

## TradingView
- Adauga scriptul din `pine/ai_context_pack.pine` pe chart.
- Create Alert → Any alert() function call.
- Webhook URL: `https://<host>/tv`
- Message: lasa gol (Pine trimite JSON-ul).
- Frequency: Once per bar close.
