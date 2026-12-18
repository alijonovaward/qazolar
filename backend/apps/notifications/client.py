import json
import logging
import urllib.error
import urllib.request

from django.conf import settings

logger = logging.getLogger(__name__)

TELEGRAM_API_URL = "https://api.telegram.org/bot{token}/sendMessage"


def send_message(chat_id: int, text: str, parse_mode: str | None = None) -> None:
    """Best-effort — one user's chat being blocked/deleted shouldn't break
    the batch send for everyone else, so failures are logged, not raised.
    parse_mode="Markdown" is how a caller gets a ```-wrapped block rendered
    as monospace (see services.build_habits_message's column alignment,
    which only lines up in a fixed-width font)."""
    payload: dict = {"chat_id": chat_id, "text": text}
    if parse_mode:
        payload["parse_mode"] = parse_mode
    body = json.dumps(payload).encode("utf-8")
    request = urllib.request.Request(
        TELEGRAM_API_URL.format(token=settings.TELEGRAM_BOT_TOKEN),
        data=body,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        urllib.request.urlopen(request, timeout=10)
    except urllib.error.URLError:
        logger.warning("Telegram sendMessage failed for chat_id=%s", chat_id, exc_info=True)
