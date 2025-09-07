from django.test import TestCase

# Create your tests here.
# habits/tests/test_habits.py
from django.test import TestCase
from rest_framework.test import APIClient, APITestCase
from django.contrib.auth.models import User
from django.urls import reverse
from .models import Habit, TelegramProfile
from . import tasks
from unittest.mock import patch
from django.utils import timezone
import datetime

class HabitApiTests(APITestCase):

    def setUp(self):
        self.u1 = User.objects.create_user(username='u1', password='p')
        self.u2 = User.objects.create_user(username='u2', password='p')
        self.client = APIClient()

    def test_user_cannot_see_others_habits(self):
        Habit.objects.create(owner=self.u1, place="home", time="12:00:00", action="do something")
        self.client.force_authenticate(self.u2)
        r = self.client.get(reverse('habits:habit-list'))
        self.assertEqual(r.status_code, 200)
        data = r.json()
        # Если используется пагинация, results; иначе список
        results = data.get('results', data)
        self.assertEqual(len(results), 0)

    def test_cannot_set_reward_and_linked_habit(self):
        # создаём приятную привычку
        self.client.force_authenticate(self.u1)
        pleasant_payload = {
            "place": "home",
            "time": "12:00:00",
            "action": "bath",
            "is_pleasant": True
        }
        r1 = self.client.post(reverse('habits:habit-list'), data=pleasant_payload, format='json')
        self.assertEqual(r1.status_code, 201)
        pleasant_id = r1.json()['id']

        # пытаемся создать полезную привычку с reward и linked_habit одновременно
        payload = {
            "place": "park",
            "time": "13:00:00",
            "action": "run",
            "linked_habit": pleasant_id,
            "reward": "ice-cream"
        }
        r2 = self.client.post(reverse('habits:habit-list'), data=payload, format='json')
        self.assertEqual(r2.status_code, 400)
        self.assertIn('Нельзя одновременно', str(r2.content.decode('utf-8')))

class TasksTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='tuser', password='p')
        # привязка telegram profile
        self.profile = TelegramProfile.objects.create(user=self.user, chat_id="12345")

    @patch('habits.tasks.requests.post')
    def test_send_single_reminder_impl_updates_last_reminder(self, mock_post):
        # Настроим мок ответа requests.post
        mock_resp = mock_post.return_value
        mock_resp.status_code = 200
        mock_resp.raise_for_status.return_value = None

        # создаём привычку на текущее время
        now = timezone.localtime()
        t = now.time().replace(second=0, microsecond=0)
        habit = Habit.objects.create(owner=self.user, place="home", time=t, action="do test")

        # вызов синхронной реализации
        ok = tasks._send_single_reminder_impl(habit.pk)
        self.assertTrue(ok)

        habit.refresh_from_db()
        self.assertIsNotNone(habit.last_reminder_sent)
