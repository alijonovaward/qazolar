from celery import shared_task
from django.contrib.auth import get_user_model

from .client import send_message
from .services import build_habits_message, build_qazo_message

User = get_user_model()


def _linked_users():
    return User.objects.filter(is_active=True, telegram_chat_id__isnull=False)


@shared_task
def send_qazo_reminders() -> None:
    for user in _linked_users():
        send_message(user.telegram_chat_id, build_qazo_message(user), parse_mode="Markdown")


@shared_task
def send_habit_reminders() -> None:
    for user in _linked_users():
        message = build_habits_message(user)
        if message is not None:
            send_message(user.telegram_chat_id, message, parse_mode="Markdown")
