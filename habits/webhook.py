# habits/webhook.py
import json
import requests
from django.views.decorators.csrf import csrf_exempt
from django.http import JsonResponse, HttpResponse
from .models import TelegramProfile
from django.conf import settings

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
                # отправим пользователю подтверждение
                _send_message(chat_id, "Привязка завершена. Теперь вы будете получать напоминания.")
            except TelegramProfile.DoesNotExist:
                _send_message(chat_id, "Неверный код привязки.")
    return JsonResponse({"ok": True})

def _send_message(chat_id, text):
    url = f"https://api.telegram.org/bot{settings.TELEGRAM_BOT_TOKEN}/sendMessage"
    try:
        requests.post(url, json={"chat_id": chat_id, "text": text}, timeout=10)
    except Exception:
        # просто игнорируем ошибки подтверждения
        pass
