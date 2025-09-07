from django.urls import path

from . import webhook
from .apps import HabitsConfig
from .views import HabitList, HabitDetail, PublicHabitList, GenerateTelegramLinkAPIView, MarkHabitDoneAPIView

app_name = HabitsConfig.name
urlpatterns = [
    path('habits/', HabitList.as_view(), name='habit-list'),
    path('public-habits/', PublicHabitList.as_view(), name='public-habit-list'),
    path('habits/<int:pk>/', HabitDetail.as_view(), name='habit-detail'),
    path('telegram/generate-link/', GenerateTelegramLinkAPIView.as_view(), name='tg-generate-link'),
    path('telegram/webhook/', webhook.telegram_webhook, name='tg-webhook'),
    path('habits/<int:pk>/done/', MarkHabitDoneAPIView.as_view(), name='habit-done'),
]
