
import json
from django.views.decorators.csrf import csrf_exempt
from django.http import JsonResponse, HttpResponse
from .models import TelegramProfile
from .utils import send_telegram_message


@csrf_exempt
def telegram_webhook(request):
    if request.method != 'POST':
        return HttpResponse(status=405)

    payload = json.loads(request.body.decode('utf-8'))
    message = payload.get('message') or {}
    text = message.get('text', '')
    chat = message.get('chat', {})
    chat_id = chat.get('id')

    if text.startswith('/start'):
        parts = text.split()
        token = parts[1] if len(parts) > 1 else None
        if token:
            try:
                profile = TelegramProfile.objects.get(linking_token=token)
                profile.chat_id = str(chat_id)
                profile.linking_token = None
                profile.save(update_fields=['chat_id', 'linking_token'])
                send_telegram_message(chat_id, "✅ Привязка завершена. Теперь вы будете получать напоминания.")
            except TelegramProfile.DoesNotExist:
                send_telegram_message(chat_id, "❌ Неверный код привязки.")

    return JsonResponse({"ok": True})
