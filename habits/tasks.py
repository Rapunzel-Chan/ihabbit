# habits/tasks.py
from celery import shared_task
from django.utils import timezone
from django.conf import settings
from .models import Habit
import requests
from celery.utils.log import get_task_logger

logger = get_task_logger(__name__)

def _make_message_for(habit: Habit):
    lines = [habit.get_display_sentence()]
    reward_text = habit.get_reward_text()
    if reward_text:
        lines.append(f"🎁 Вознаграждение: {reward_text}")
    return "\n".join(lines)

def _send_message_http(chat_id, text):
    url = f"https://api.telegram.org/bot{settings.TELEGRAM_BOT_TOKEN}/sendMessage"
    resp = requests.post(url, json={"chat_id": chat_id, "text": text}, timeout=10)
    resp.raise_for_status()
    return resp

def _send_single_reminder_impl(habit_id):
    """
    Синхронная реализация для использования в тестах и внутри задачи.
    Возвращает True при успешной отправке, False при пропуске.
    """
    from django.utils import timezone
    try:
        habit = Habit.objects.select_related('owner', 'owner__telegram_profile', 'linked_habit').get(pk=habit_id)
    except Habit.DoesNotExist:
        return False

    tp = getattr(habit.owner, 'telegram_profile', None)
    if not tp or not tp.chat_id:
        # нет куда отправлять
        return False

    now = timezone.now()
    # проверка: если уже отправлено сегодня — пропускаем
    if habit.last_reminder_sent and habit.last_reminder_sent.date() == now.date():
        return False

    # проверка по periodicity и last_performed:
    if habit.last_performed:
        days_since = (now.date() - habit.last_performed.date()).days
        if days_since < habit.periodicity_days:
            return False

    text = _make_message_for(habit)
    try:
        _send_message_http(tp.chat_id, text)
        habit.last_reminder_sent = now
        habit.save(update_fields=['last_reminder_sent'])
        return True
    except requests.RequestException as exc:
        logger.exception("Failed to send Telegram message for habit %s: %s", habit.pk, exc)
        raise

@shared_task(bind=True)
def send_single_reminder(self, habit_id):
    """Celery task wrapper: retry в случае сетевых ошибок."""
    try:
        return _send_single_reminder_impl(habit_id)
    except Exception as exc:
        # retry (можно настроить max_retries и delay при декораторе)
        raise self.retry(exc=exc, countdown=60)

@shared_task
def scan_and_enqueue_due():
    """Периодическая задача: находит привычки с текущим часом/минутой и ставит задачу отправки."""
    from django.utils import timezone
    now = timezone.localtime()
    hour = now.hour
    minute = now.minute

    due_qs = Habit.objects.filter(time__hour=hour, time__minute=minute).values_list('pk', flat=True)
    for pk in due_qs:
        # ставим на отправку отдельную задачу для каждой привычки
        send_single_reminder.delay(pk)
