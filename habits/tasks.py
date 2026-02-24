from celery import shared_task
from celery.utils.log import get_task_logger
from django.utils import timezone

from .models import Habit
from .utils import send_telegram_message

logger = get_task_logger(__name__)


def make_message_for(habit: Habit) -> str:
    lines = [habit.get_display_sentence()]
    reward_text = habit.get_reward_text()
    if reward_text:
        lines.append(f"Вознаграждение: {reward_text}")
    return "\n".join(lines)


def send_single_reminder(habit_id: int) -> bool:
    try:
        habit = Habit.objects.select_related("owner", "owner__telegram_profile", "linked_habit").get(pk=habit_id)
    except Habit.DoesNotExist:
        return False

    tp = getattr(habit.owner, "telegram_profile", None)
    if not tp or not tp.chat_id:
        return False

    now = timezone.localtime()

    if habit.last_reminder_sent:
        delta_days = (now.date() - habit.last_reminder_sent.date()).days
        if delta_days < habit.periodicity_days:
            return False

    text = make_message_for(habit)
    resp = send_telegram_message(tp.chat_id, text, raise_errors=True)
    if resp:
        habit.last_reminder_sent = now
        habit.save(update_fields=["last_reminder_sent"])
        return True
    return False


@shared_task(bind=True)
def send_single_reminder_pub(self, habit_id):
    """Celery task wrapper: retry в случае сетевых ошибок."""
    try:
        return send_single_reminder_pub(habit_id)
    except Exception as exc:
        raise self.retry(exc=exc, countdown=60)


@shared_task
def scan_and_enqueue_due():
    """Периодическая задача: находит привычки с текущим временем и ставит задачу отправки."""
    now = timezone.localtime()
    due_qs = Habit.objects.filter(time__hour=now.hour, time__minute=now.minute).values_list("pk", flat=True)
    for pk in due_qs:
        send_single_reminder.delay(pk)
