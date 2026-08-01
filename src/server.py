import logfire
from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.responses import HTMLResponse

from src.config import settings
from src.db import get_db
from src.graph import run_butler
from src.webhook import handle_linq_webhook

app = FastAPI(title="AI Butler")
logfire.configure()
logfire.instrument_fastapi(app)

DEFAULT_HOUSEHOLD_ID = "household_demo"

@app.post("/webhook/linq")
async def linq_webhook(request: Request,
                       x_linq_signature: str | None = Header(default=None)):
    body = await request.body()
    try:
        event = await handle_linq_webhook(body, x_linq_signature or "")
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    conn = await get_db()
    try:
        result = await run_butler(event, household_id=DEFAULT_HOUSEHOLD_ID, conn=conn)
    finally:
        await conn.close()
    return {"status": "ok", "message": result}

@app.get("/pay", response_class=HTMLResponse)
async def serve_payment_page(session_id: str):
    """Serve the minimal HTML page that mounts the Prava checkout SDK."""
    with open("src/templates/pay.html", "r", encoding="utf-8") as f:  # noqa: ASYNC230
        html = f.read()
    # Inject the publishable key dynamically
    prava_key = settings.prava_api_key
    key_script = f"<script>window.PRAVA_PUBLISHABLE_KEY = '{prava_key}';</script>"
    return html.replace("<head>", f"<head>{key_script}")

@app.get("/health")
async def health():
    return {"status": "ok"}
