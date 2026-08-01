"""Mocked tests for src/prava_client.py — Task 9 Step 1 (TDD).

Uses respx to intercept httpx calls so tests run fully offline.
PRAVA_ENV is always sandbox in these tests.
Run:  pytest tests/test_prava_client.py -v
"""
from unittest.mock import MagicMock, patch

import httpx
import pytest
import respx


@pytest.fixture
def sandbox_settings(monkeypatch):
    """Ensure settings always reflect sandbox mode."""
    mock_cfg = MagicMock()
    mock_cfg.prava_env = "sandbox"
    mock_cfg.prava_secret_key = "sk_test_fake"
    with patch("src.prava_client.settings", mock_cfg):
        yield mock_cfg


@respx.mock
@pytest.mark.asyncio
async def test_create_session_sandbox(sandbox_settings):
    """prava_create_session must POST to sandbox and return the session dict."""
    respx.post("https://sandbox.api.prava.space/v1/sessions").mock(
        return_value=httpx.Response(
            200,
            json={"session_id": "ses_123", "iframe_url": "https://checkout.prava.space/ses_123"},
        )
    )
    from src.prava_client import prava_create_session

    result = await prava_create_session(1000.0, "user_1")
    assert result["session_id"] == "ses_123"
    assert "iframe_url" in result


@respx.mock
@pytest.mark.asyncio
async def test_create_session_raises_on_error(sandbox_settings):
    """prava_create_session must raise on non-2xx responses."""
    respx.post("https://sandbox.api.prava.space/v1/sessions").mock(
        return_value=httpx.Response(422, json={"error": "bad request"})
    )
    from src.prava_client import prava_create_session

    with pytest.raises(httpx.HTTPStatusError):
        await prava_create_session(1000.0, "user_1")


@respx.mock
@pytest.mark.asyncio
async def test_poll_payment_returns_on_approved(sandbox_settings):
    """prava_poll_payment must return immediately when status == APPROVED."""
    respx.get(
        "https://sandbox.api.prava.space/v1/sessions/ses_123/payment-result"
    ).mock(
        return_value=httpx.Response(
            200,
            json={
                "status": "APPROVED",
                "network_token": "tok_abc",
                "dynamic_cvv": "123",
            },
        )
    )
    from src.prava_client import prava_poll_payment

    result = await prava_poll_payment("ses_123", timeout_sec=10)
    assert result["status"] == "APPROVED"
    assert result["network_token"] == "tok_abc"


@respx.mock
@pytest.mark.asyncio
async def test_poll_payment_timeout(sandbox_settings):
    """prava_poll_payment must raise TimeoutError when status never resolves."""
    # Return pending every time — never APPROVED/DECLINED
    respx.get(
        "https://sandbox.api.prava.space/v1/sessions/ses_xyz/payment-result"
    ).mock(return_value=httpx.Response(200, json={"status": "PENDING"}))

    from src.prava_client import prava_poll_payment

    # timeout_sec=5 with sleep patched to no-op gives 1 poll (5//5=1 iter)
    with pytest.raises(TimeoutError), patch("asyncio.sleep", return_value=None):
            await prava_poll_payment("ses_xyz", timeout_sec=5)
