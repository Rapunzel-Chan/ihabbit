from django.urls import path

from . import webhook
from .views import HabitList, HabitDetail, PublicHabitList, GenerateTelegramLinkAPIView

urlpatterns = [
    path('habits/', HabitList.as_view(), name='habit-list'),
    path('public-habits/', PublicHabitList.as_view(), name='public-habit-list'),
    path('habits/<int:pk>/', HabitDetail.as_view(), name='habit-detail'),
    path('telegram/generate-link/', GenerateTelegramLinkAPIView.as_view(), name='tg-generate-link'),
    path('telegram/webhook/', webhook.telegram_webhook, name='tg-webhook'),  # webhook-бекэнд
]
