import random

from django.conf import settings
from django.core.validators import MinValueValidator, MaxValueValidator
from django.db import models
from django.contrib.auth.models import User
# Create your models here.


class TelegramProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="telegram_profile")
    chat_id = models.CharField(max_length=100, unique=True, null=True, blank=True)
    linking_token = models.CharField(max_length=64, unique=True, null=True, blank=True)  # для привязки /start=<token>
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"TG:{self.user.username} chat:{self.chat_id}"

class Habit(models.Model):
    owner = models.ForeignKey(User, related_name='habits', on_delete=models.CASCADE)
    place = models.CharField(max_length=255)
    time = models.TimeField()
    action = models.CharField(max_length=255)  # текстовое описание действия
    is_pleasant = models.BooleanField(default=False)  # признак приятной привычки
    linked_habit = models.ForeignKey(
        'self', null=True, blank=True, on_delete=models.SET_NULL, related_name="linked_by"
    )  # ссылка на связанную привычку
    periodicity_days = models.PositiveSmallIntegerField(default=1, validators=[MinValueValidator(1), MaxValueValidator(7)])  # периодичность выполнения (по умолчанию ежедневно)
    reward = models.TextField(null=True, blank=True)
    use_random_reward = models.BooleanField(default=False)
    execution_time_seconds = models.PositiveSmallIntegerField(
        default=120,
        validators=[MinValueValidator(1), MaxValueValidator(120)]
    )
    last_performed = models.DateTimeField(null=True, blank=True)
    last_reminder_sent = models.DateTimeField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    # время выполнения
    is_public = models.BooleanField(default=False)  # признак публичной привычки

    def get_reward_text(self):
        """Возвращает текст вознаграждения (приоритет: linked_habit -> random -> reward)"""
        if self.linked_habit:
            return self.linked_habit.action
        if self.use_random_reward:
            pool = getattr(settings, "HABIT_DEFAULT_REWARDS", [])
            if pool:
                return random.choice(pool)
        if self.reward:
            return self.reward
        return None

    def get_display_sentence(self):
        """'Я буду [action] в [time] в [place]' — строка для UI и для Telegram"""
        return f"Я буду {self.action} в {self.time.strftime('%H:%M')} в {self.place}"

    def __str__(self):
        return f"{self.owner.username}: {self.action} @ {self.time.strftime('%H:%M')}"

    def __str__(self):
        return f"{self.owner.username}: {self.action} @ {self.time}"