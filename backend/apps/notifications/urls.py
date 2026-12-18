from django.urls import path

from . import views

urlpatterns = [
    path("telegram/link-token/", views.TelegramLinkTokenView.as_view(), name="telegram-link-token"),
    path("telegram/webhook/", views.TelegramWebhookView.as_view(), name="telegram-webhook"),
]
