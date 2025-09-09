import json
from datetime import time
from unittest.mock import patch

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIClient, APITestCase

from habits import tasks
from habits.models import Habit, TelegramProfile
from habits.webhook import telegram_webhook


class HabitModelSerializerTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="user1", password="pass")
        self.client = APIClient()
        self.client.force_authenticate(self.user)

    def test_create_habit_with_reward(self):
        payload = {"place": "home", "time": "12:00:00", "action": "read", "reward": "ice-cream"}
        response = self.client.post(reverse("habits:habit-list"), data=payload, format="json")
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()["reward"], "ice-cream")

    def test_create_habit_with_linked_pleasant(self):
        pleasant = Habit.objects.create(
            owner=self.user, place="home", time="10:00:00", action="bath", is_pleasant=True
        )
        payload = {"place": "park", "time": "12:00:00", "action": "run", "linked_habit": pleasant.id}
        response = self.client.post(reverse("habits:habit-list"), data=payload, format="json")
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()["linked_habit"], pleasant.id)

    def test_invalid_reward_and_linked(self):
        pleasant = Habit.objects.create(
            owner=self.user, place="home", time="10:00:00", action="bath", is_pleasant=True
        )
        payload = {"place": "park", "time": "12:00:00", "action": "run", "linked_habit": pleasant.id, "reward": "cake"}
        response = self.client.post(reverse("habits:habit-list"), data=payload, format="json")
        self.assertEqual(response.status_code, 400)
        self.assertIn("Нельзя одновременно", response.content.decode())


class HabitApiTests(APITestCase):
    def setUp(self):
        self.user1 = User.objects.create_user(username="user1", password="password1")
        self.user2 = User.objects.create_user(username="user2", password="password2")
        self.client = APIClient()

    def test_user_cannot_see_others_habits(self):
        Habit.objects.create(owner=self.user1, place="home", time="12:00:00", action="do something")
        self.client.force_authenticate(self.user2)
        response = self.client.get(reverse("habits:habit-list"))
        self.assertEqual(response.status_code, 200)
        results = response.json().get("results", response.json())
        self.assertEqual(len(results), 0)

    def test_public_habit_list(self):
        Habit.objects.create(owner=self.user1, place="home", time="12:00:00", action="public habit", is_public=True)
        response = self.client.get(reverse("habits:public-habit-list"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.json()), 1)


class HabitTasksTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="taskuser", password="pass")
        self.profile = TelegramProfile.objects.create(user=self.user, chat_id="12345")

    @patch("habits.utils.requests.post")
    def test_send_single_reminder_impl_updates_last_reminder(self, mock_post):
        mock_resp = mock_post.return_value
        mock_resp.status_code = 200
        mock_resp.raise_for_status.return_value = None

        now = timezone.localtime()
        time_current = time(now.hour, now.minute)
        habit = Habit.objects.create(owner=self.user, place="home", time=time_current, action="do test")

        ok = tasks.send_single_reminder(habit.pk)
        self.assertTrue(ok)

        habit.refresh_from_db()
        self.assertIsNotNone(habit.last_reminder_sent)


class HabitWebhookTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="webuser", password="passw")
        self.profile = TelegramProfile.objects.create(user=self.user, linking_token="token123")

    @patch("habits.webhook.send_telegram_message")
    def test_telegram_webhook_start(self, mock_send):
        payload = {"message": {"text": "/start token123", "chat": {"id": 12345}}}
        request = type("Request", (), {"method": "POST", "body": json.dumps(payload).encode()})
        response = telegram_webhook(request)
        self.assertEqual(response.status_code, 200)
        self.profile.refresh_from_db()
        self.assertEqual(self.profile.chat_id, "12345")
        self.assertIsNone(self.profile.linking_token)
        mock_send.assert_called_once()

    @patch("habits.webhook.send_telegram_message")
    def test_telegram_webhook_invalid_token(self, mock_send):
        payload = {"message": {"text": "/start wrongtoken", "chat": {"id": 12345}}}
        request = type("Request", (), {"method": "POST", "body": json.dumps(payload).encode()})
        response = telegram_webhook(request)
        self.assertEqual(response.status_code, 200)
        mock_send.assert_called_once()


class HabitTasksEdgeCasesTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="taskuser2", password="pass1")
        self.profile = TelegramProfile.objects.create(user=self.user, chat_id="12345")

    def test_send_single_reminder_no_habit(self):
        wrong_profile = tasks.send_single_reminder(9999)
        self.assertFalse(wrong_profile)

    def test_send_single_reminder_no_telegram_profile(self):
        habit = Habit.objects.create(owner=self.user, place="home", time="12:00:00", action="do test")
        self.profile.delete()
        wrong_profile = tasks.send_single_reminder(habit.pk)
        self.assertFalse(wrong_profile)

    @patch("habits.utils.requests.post")
    def test_send_single_reminder_already_sent_today(self, mock_post):
        habit = Habit.objects.create(
            owner=self.user, place="home", time="12:00:00", action="do test", last_reminder_sent=timezone.now()
        )
        wrong_profile = tasks.send_single_reminder(habit.pk)
        self.assertFalse(wrong_profile)


class HabitViewsExtraTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="viewuser", password="password1")
        self.client.force_authenticate(self.user)

    def test_mark_habit_done(self):
        habit = Habit.objects.create(owner=self.user, place="home", time="12:00:00", action="test")
        response = self.client.post(reverse("habits:habit-done", args=[habit.pk]))
        self.assertEqual(response.status_code, 200)
        habit.refresh_from_db()
        self.assertIsNotNone(habit.last_performed)

    def test_generate_telegram_link(self):
        response = self.client.post(reverse("habits:tg-generate-link"))
        self.assertEqual(response.status_code, 200)
        self.assertIn("link", response.json())


class HabitWebhookEdgeCasesTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="webuser2", password="password2")
        self.profile = TelegramProfile.objects.create(user=self.user, linking_token="token456")

    @patch("habits.webhook.send_telegram_message")
    def test_webhook_post_without_start(self, mock_send):
        payload = {"message": {"text": "hello", "chat": {"id": 999}}}
        request = type("Request", (), {"method": "POST", "body": json.dumps(payload).encode()})
        response = telegram_webhook(request)
        self.assertEqual(response.status_code, 200)
        mock_send.assert_not_called()

    @patch("habits.webhook.send_telegram_message")
    def test_webhook_get_method(self, mock_send):
        request = type("Request", (), {"method": "GET", "body": b""})
        response = telegram_webhook(request)
        self.assertEqual(response.status_code, 405)
        mock_send.assert_not_called()
