import asyncio
import json
import httpx
import logfire
from tenacity import retry, stop_after_attempt, wait_random_exponential, retry_if_exception_type

from src.config import settings

# Global lock to serialize Gemini requests
GEMINI_LOCK = asyncio.Lock()

def _gemini_url() -> str:
    if not settings.gemini_api_key:
        raise RuntimeError("GEMINI_API_KEY is required")
    return (
        "https://generativelanguage.googleapis.com/v1beta/models/"
        f"{settings.gemini_model}:generateContent"
    )

def _gemini_headers() -> dict[str, str]:
    return {"x-goog-api-key": settings.gemini_api_key or ""}

def _parse_gemini_json(data: dict) -> dict:
    try:
        text = data["candidates"][0]["content"]["parts"][0]["text"]
    except (KeyError, IndexError) as exc:
        raise ValueError(f"Gemini response did not include text content: {data}") from exc

    text = text.strip()
    if text.startswith("```"):
        text = text.strip("`")
        text = text.removeprefix("json")
    return json.loads(text.strip())

@retry(
    stop=stop_after_attempt(3),
    wait=wait_random_exponential(multiplier=1, max=10),
    retry=retry_if_exception_type(httpx.HTTPStatusError),
    reraise=True
)
async def gemini_generate_json(parts: list[dict]) -> dict:
    body = {
        "contents": [{"role": "user", "parts": parts}],
        "generationConfig": {
            "temperature": 0,
            "response_mime_type": "application/json",
        },
    }
    
    async with GEMINI_LOCK:
        try:
            async with httpx.AsyncClient(timeout=30) as client:
                resp = await client.post(_gemini_url(), headers=_gemini_headers(), json=body)
                if resp.status_code == 429:
                    logfire.warn("Gemini 429 Rate Limit hit, Tenacity will backoff and retry")
                resp.raise_for_status()
                return _parse_gemini_json(resp.json())
        finally:
            # Force a small sleep before releasing lock to ensure we don't blast the API
            await asyncio.sleep(1.0)
