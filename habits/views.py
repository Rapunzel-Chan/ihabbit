import secrets
from django.utils import timezone
from django.shortcuts import render

# Create your views here.
from rest_framework.generics import ListCreateAPIView, RetrieveUpdateDestroyAPIView, ListAPIView
from rest_framework.permissions import IsAuthenticated, AllowAny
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

    # def perform_create(self, serializer):
    #     serializer.save(owner=self.request.user)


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
    """API: генерирует ссылку вида https://t.me/<BOT_USERNAME>?start=<token>"""
    permission_classes = [IsAuthenticated]

    def post(self, request):
        token = secrets.token_urlsafe(24)
        profile, created = TelegramProfile.objects.get_or_create(user=request.user)
        profile.linking_token = token
        profile.chat_id = None
        profile.save(update_fields=['linking_token', 'chat_id'])
        bot_username = settings.BOT_USERNAME
        link = f"https://t.me/{bot_username}?start={token}"
        return Response({"link": link})


from rest_framework.views import APIView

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