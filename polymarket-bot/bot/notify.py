"""Prints messages, and also sends them to your phone through Telegram if you set it up."""
from __future__ import annotations

import os

import requests


def notify(text: str) -> None:
    print(text)
    token, chat = os.environ.get("TELEGRAM_BOT_TOKEN"), os.environ.get("TELEGRAM_CHAT_ID")
    if not token or not chat:
        return
    try:
        requests.post(f"https://api.telegram.org/bot{token}/sendMessage",
                      data={"chat_id": chat, "text": text}, timeout=10)
    except requests.RequestException as e:
        print(f"(Telegram message failed: {e})")
