# habits/utils.py
import logging

import requests
from django.conf import settings

logger = logging.getLogger(__name__)


def send_telegram_message(chat_id, text, raise_errors=False):
    """Унифицированная отправка сообщений в Telegram API"""
    url = f"https://api.telegram.org/bot{settings.TELEGRAM_BOT_TOKEN}/sendMessage"
    try:
        resp = requests.post(url, json={"chat_id": chat_id, "text": text}, timeout=10)
        resp.raise_for_status()
        return resp
    except requests.RequestException as exc:
        logger.warning("Ошибка отправки в Telegram: %s", exc)
        if raise_errors:
            raise
        return None
