import secrets

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.db import IntegrityError
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .client import send_message

User = get_user_model()

LINK_TOKEN_CACHE_PREFIX = "telegram-link-token:"
# Long enough to open Telegram and tap Start, short enough that a leaked/
# unused link can't be replayed days later.
LINK_TOKEN_TTL_SECONDS = 600


class TelegramLinkTokenView(APIView):
    """Issues a one-time token for the /start deep link — stored in the
    cache (Redis), never the database, since it's throwaway state with a
    10-minute lifetime, not a record worth keeping."""

    permission_classes = [IsAuthenticated]

    def post(self, request):
        token = secrets.token_urlsafe(16)
        cache.set(f"{LINK_TOKEN_CACHE_PREFIX}{token}", request.user.id, LINK_TOKEN_TTL_SECONDS)
        return Response(
            {"link": f"https://t.me/{settings.TELEGRAM_BOT_USERNAME}?start={token}"}
        )


class TelegramWebhookView(APIView):
    """Called by Telegram itself, not our frontend — authenticated instead
    by the secret Telegram attaches on every request once it's registered
    via setWebhook's secret_token (see deploy notes), not by our own
    cookie/JWT auth."""

    permission_classes = [AllowAny]

    def post(self, request):
        if request.headers.get(
            "X-Telegram-Bot-Api-Secret-Token"
        ) != settings.TELEGRAM_WEBHOOK_SECRET:
            return Response(status=404)

        message = request.data.get("message") or {}
        text = (message.get("text") or "").strip()
        chat_id = message.get("chat", {}).get("id")

        if chat_id and text.startswith("/start"):
            token = text.removeprefix("/start").strip()
            self._handle_start(chat_id, token)

        # Always 200 — anything else (non-text updates, unrecognized
        # commands) is simply ignored, and Telegram retries a non-2xx
        # response, which would just repeat the ignoring.
        return Response(status=200)

    def _handle_start(self, chat_id: int, token: str) -> None:
        if not token:
            send_message(
                chat_id,
                "Profilingizdagi \"Telegram bilan ulanish\" tugmasidan foydalaning.",
            )
            return

        cache_key = f"{LINK_TOKEN_CACHE_PREFIX}{token}"
        user_id = cache.get(cache_key)
        if user_id is None:
            send_message(chat_id, "Havola eskirgan, profildan qaytadan urinib ko'ring.")
            return

        cache.delete(cache_key)
        try:
            User.objects.filter(pk=user_id).update(telegram_chat_id=chat_id)
        except IntegrityError:
            # This Telegram chat is already linked to a different account.
            send_message(chat_id, "Bu Telegram allaqachon boshqa akkauntga ulangan.")
            return
        send_message(chat_id, "✅ Ulandi! Endi kunlik eslatmalar shu yerga keladi.")
