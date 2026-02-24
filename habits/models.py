import random

from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models

# Create your models here.


class TelegramProfile(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="telegram_profile")
    chat_id = models.CharField(max_length=100, unique=True, null=True, blank=True)
    linking_token = models.CharField(max_length=64, unique=True, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"TG:{self.user.username} chat:{self.chat_id}"


class Habit(models.Model):
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, related_name="habits", on_delete=models.CASCADE)
    place = models.CharField(max_length=255)
    time = models.TimeField()
    action = models.CharField(max_length=255)
    is_pleasant = models.BooleanField(default=False)
    linked_habit = models.ForeignKey(
        "self", null=True, blank=True, on_delete=models.SET_NULL, related_name="linked_by"
    )
    periodicity_days = models.PositiveSmallIntegerField(
        default=1, validators=[MinValueValidator(1), MaxValueValidator(7)]
    )
    reward = models.TextField(null=True, blank=True)
    use_random_reward = models.BooleanField(default=False)
    execution_time_seconds = models.PositiveSmallIntegerField(
        default=120, validators=[MinValueValidator(1), MaxValueValidator(120)]
    )
    last_performed = models.DateTimeField(null=True, blank=True)
    last_reminder_sent = models.DateTimeField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    is_public = models.BooleanField(default=False)

    def get_reward_text(self):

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
        return f"Я буду {self.action} в {self.time.strftime('%H:%M')} в {self.place}"

    def __str__(self):
        return f"{self.owner.username}: {self.action} @ {self.time.strftime('%H:%M')}"
