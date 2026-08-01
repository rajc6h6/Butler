import pytest

from src.confirm import format_parsed_list, handle_confirmation_reply
from src.models import ParsedItem, ParsedList


def _list():
    return ParsedList(
        items=[
            ParsedItem(raw_name="aata", qty=2.0, unit="kg", confidence=0.95),
            ParsedItem(raw_name="doodh", qty=0.5, unit="L", confidence=0.88),
        ]
    )


def test_format_includes_all_items():
    text = format_parsed_list(_list())
    assert "aata" in text and "2" in text and "kg" in text and "doodh" in text


def test_format_starts_with_prefix():
    assert format_parsed_list(_list()).startswith("I read:")


@pytest.mark.parametrize(
    "reply,expected",
    [
        ("Y", True),
        ("yes", True),
        ("haan", True),
        ("ok", True),
        ("YES", True),
    ],
)
async def test_affirmative_replies(reply, expected):
    confirmed, correction = await handle_confirmation_reply(reply)
    assert confirmed is True and correction is None


@pytest.mark.parametrize("reply", ["no", "nahi", "change doodh to 1L"])
async def test_non_affirmative_returns_correction(reply):
    confirmed, correction = await handle_confirmation_reply(reply)
    assert confirmed is False and correction == reply
