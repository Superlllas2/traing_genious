"""Telegram messages to Ilia's chat only (TELEGRAM_CHAT_ID). Never logs the token."""
import json
import urllib.parse

from .config import load_env
from .net import FetchError, fetch


def send(text, html=True):
    env = load_env()
    token, chat = env.get("TELEGRAM_BOT_TOKEN"), env.get("TELEGRAM_CHAT_ID")
    if not token or not chat:
        return False, "Telegram not configured"
    fields = {"chat_id": chat, "text": text[:4000]}
    if html:
        fields["parse_mode"] = "HTML"
        fields["link_preview_options"] = json.dumps({"is_disabled": True})
    try:
        status, _, body = fetch("telegram", "https://api.telegram.org/bot" + token + "/sendMessage",
                                data=urllib.parse.urlencode(fields).encode(), tries=2)
        return json.loads(body).get("ok", False), ""
    except FetchError as e:
        return False, str(e)
