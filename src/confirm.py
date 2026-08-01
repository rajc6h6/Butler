import logfire

from src.models import ParsedList
from src.webhook import send_linq_message

_AFFIRMATIVES = {"y", "yes", "haan", "ok", "proceed", "confirm", "ha", "han", "theek hai"}


def format_parsed_list(parsed: ParsedList) -> str:
    lines = ["I read:"]
    for item in parsed.items:
        lines.append(f"  * {item.qty} {item.unit} {item.raw_name}")
    lines.append("\nReply Y to proceed, or correct any item.")
    return "\n".join(lines)


async def send_confirmation_request(parsed: ParsedList, to: str, session_id: str) -> str:
    with logfire.span("node.confirm.send", session_id=session_id):
        msg = format_parsed_list(parsed)
        await send_linq_message(to, msg)
        logfire.info("confirmation sent", to=to, item_count=len(parsed.items))
        return msg


async def handle_confirmation_reply(reply_text: str) -> tuple[bool, str | None]:
    normalized = reply_text.strip().lower()
    words = set(normalized.split())
    if words & _AFFIRMATIVES or normalized in _AFFIRMATIVES:
        return True, None
    return False, reply_text
