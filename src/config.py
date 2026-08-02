from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    openai_api_key: str | None = None
    gemini_api_key: str | None = None
    gemini_model: str = "gemini-2.0-flash"
    linq_api_key: str
    linq_webhook_secret: str  # HMAC-SHA256 verification
    linq_phone_number: str  # your Linq number e.g. +12125551234
    prava_api_key: str  # publishable key (pk_test_... / pk_live_...)
    prava_secret_key: str  # secret key (sk_test_... / sk_live_...)
    prava_env: str = "sandbox"  # "sandbox" | "production"
    prava_mandate_id: str = ""  # pre-created mandate ID; set per-household at runtime
    ngrok_host: str = "http://localhost:8000"  # tunneled public URL for /pay endpoint
    database_url: str  # postgresql+asyncpg://...
    place_real_zepto_order: bool = False  # SAFE DEFAULT -- must explicitly set True
    household_budget_inr: int = 15000
    image_fetch_timeout_seconds: int = 5
    confirm_timeout_minutes: int = 10


settings = Settings()
