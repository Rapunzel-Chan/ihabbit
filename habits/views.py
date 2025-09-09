# Create your views here.
import secrets

from django.utils import timezone
from rest_framework.generics import ListAPIView, ListCreateAPIView, RetrieveUpdateDestroyAPIView
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from config import settings

from .models import Habit, TelegramProfile
from .serializers import HabitSerializer


class HabitList(ListCreateAPIView):
    serializer_class = HabitSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Habit.objects.filter(owner=self.request.user)


class PublicHabitList(ListAPIView):
    serializer_class = HabitSerializer
    permission_classes = [AllowAny]
    pagination_class = None

    def get_queryset(self):
        return Habit.objects.filter(is_public=True)


class HabitDetail(RetrieveUpdateDestroyAPIView):
    serializer_class = HabitSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Habit.objects.filter(owner=self.request.user)


class GenerateTelegramLinkAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        token = secrets.token_urlsafe(24)
        profile, created = TelegramProfile.objects.get_or_create(user=request.user)
        profile.linking_token = token
        profile.chat_id = None
        profile.save(update_fields=["linking_token", "chat_id"])
        bot_username = settings.BOT_USERNAME
        link = f"https://t.me/{bot_username}?start={token}"
        return Response({"link": link})


class MarkHabitDoneAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        try:
            habit = Habit.objects.get(pk=pk, owner=request.user)
        except Habit.DoesNotExist:
            return Response({"error": "Not found"}, status=404)

        habit.last_performed = timezone.now()
        habit.save(update_fields=["last_performed"])
        return Response({"status": "done", "last_performed": habit.last_performed})
