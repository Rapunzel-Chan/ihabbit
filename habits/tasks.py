
from celery import shared_task
from django.utils import timezone
from .models import Habit
from celery.utils.log import get_task_logger
from .utils import send_telegram_message

logger = get_task_logger(__name__)


def _make_message_for(habit: Habit) -> str:
    lines = [habit.get_display_sentence()]
    reward_text = habit.get_reward_text()
    if reward_text:
        lines.append(f"🎁 Вознаграждение: {reward_text}")
    return "\n".join(lines)


def _send_single_reminder_impl(habit_id: int) -> bool:
    """Синхронная реализация для использования в тестах и внутри задачи."""
    try:
        habit = Habit.objects.select_related(
            'owner', 'owner__telegram_profile', 'linked_habit'
        ).get(pk=habit_id)
    except Habit.DoesNotExist:
        return False

    tp = getattr(habit.owner, 'telegram_profile', None)
    if not tp or not tp.chat_id:
        return False  # нет куда отправлять

    now = timezone.now()

    # проверка: если уже отправлено сегодня — пропускаем
    if habit.last_reminder_sent and habit.last_reminder_sent.date() == now.date():
        return False

    text = _make_message_for(habit)
    resp = send_telegram_message(tp.chat_id, text, raise_errors=True)
    if resp:
        habit.last_reminder_sent = now
        habit.save(update_fields=['last_reminder_sent'])
        return True
    return False


@shared_task(bind=True)
def send_single_reminder(self, habit_id):
    """Celery task wrapper: retry в случае сетевых ошибок."""
    try:
        return _send_single_reminder_impl(habit_id)
    except Exception as exc:
        raise self.retry(exc=exc, countdown=60)


@shared_task
def scan_and_enqueue_due():
    """Периодическая задача: находит привычки с текущим временем и ставит задачу отправки."""
    now = timezone.localtime()
    due_qs = Habit.objects.filter(time__hour=now.hour, time__minute=now.minute).values_list('pk', flat=True)
    for pk in due_qs:
        send_single_reminder.delay(pk)
