from django.db import models
from django.contrib.auth.models import User
# Create your models here.


class Habit(models.Model):
    owner = models.ForeignKey(User, related_name='habits', on_delete=models.CASCADE)
    place = models.CharField(max_length=255)
    time = models.TimeField()
    action = models.CharField(max_length=255)  # текстовое описание действия
    is_pleasant = models.BooleanField(default=False)  # признак приятной привычки
    linked_habit = models.ForeignKey(
        'self', null=True, blank=True, on_delete=models.SET_NULL, related_name="linked_by"
    )  # ссылка на связанную привычку
    periodicity_days = models.SmallPositiveIntegerField(default=1)  # периодичность выполнения (по умолчанию ежедневно)
    reward = models.TextField(null=True, blank=True)  # вознаграждение ?
    execution_time_seconds = models.PositiveSmallIntegerField(default=120)  # время выполнения
    is_public = models.BooleanField(default=False)  # признак публичной привычки

