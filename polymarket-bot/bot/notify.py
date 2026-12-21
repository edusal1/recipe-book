"""Prints messages, and also sends them to your phone (ntfy and/or Telegram) if you set them up."""
from __future__ import annotations

import os

import requests


def notify(text: str) -> None:
    print(text)
    send_ntfy(text)
    send_telegram(text)


def send_ntfy(text: str, env=os.environ, post=requests.post) -> bool:
    topic = env.get("NTFY_TOPIC")
    if not topic:
        return False
    server = env.get("NTFY_SERVER", "https://ntfy.sh").rstrip("/")
    try:
        post(f"{server}/{topic}", data=text.encode("utf-8"),
             headers={"Title": "Polymarket bot"}, timeout=10).raise_for_status()
        return True
    except requests.RequestException as e:
        print(f"(ntfy message failed: {e})")
        return False


def send_telegram(text: str, env=os.environ, post=requests.post) -> bool:
    token, chat = env.get("TELEGRAM_BOT_TOKEN"), env.get("TELEGRAM_CHAT_ID")
    if not token or not chat:
        return False
    try:
        post(f"https://api.telegram.org/bot{token}/sendMessage",
             data={"chat_id": chat, "text": text}, timeout=10).raise_for_status()
        return True
    except requests.RequestException as e:
        print(f"(Telegram message failed: {e})")
        return False
