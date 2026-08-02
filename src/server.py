from fastapi import FastAPI, Request, HTTPException, Header
from src.webhook import handle_linq_webhook
from src.graph import run_butler
from src.db import get_db
import logfire

app = FastAPI(title="AI Butler")
import os
logfire.configure(send_to_logfire='never' if not os.getenv('LOGFIRE_TOKEN') else 'if-token-present')
logfire.instrument_fastapi(app)

DEFAULT_HOUSEHOLD_ID = "household_demo"

@app.post("/webhook/linq")
async def linq_webhook(request: Request):
    body = await request.body()
    print(f"HEADERS: {request.headers}")
    try:
        event = await handle_linq_webhook(body, dict(request.headers))
    except ValueError as e:
        print(f"WEBHOOK 400 ERROR: {e}")
        raise HTTPException(status_code=400, detail=str(e))

    if event is None:
        return {"status": "ignored"}
        
    conn = await get_db()
    try:
        result = await run_butler(event, household_id=DEFAULT_HOUSEHOLD_ID, conn=conn)
    finally:
        await conn.close()
    return {"status": "ok", "message": result}

@app.get("/health")
async def health():
    return {"status": "ok"}
