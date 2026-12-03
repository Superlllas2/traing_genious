"""Telegram messages to Ilia's chat only (TELEGRAM_CHAT_ID). Never logs the token.

Messages use Telegram HTML. Text longer than Telegram's limit is never cut inside a tag: callers should
fit their content (see digest.py); as a last resort the text is cut at a line break and open tags are
closed. If Telegram rejects the HTML, the message is sent once more as plain text.
"""
import html
import json
import re
import urllib.parse

from .config import load_env
from .net import FetchError, fetch

LIMIT = 4000


def plain(text):
    t = re.sub(r"<br\s*/?>", "\n", text)
    t = re.sub(r"<[^>]+>", "", t)
    return t.replace("&lt;", "<").replace("&gt;", ">").replace("&amp;", "&")


def link(url, label="link"):
    """A Telegram HTML link to a source, or "" when there is no usable web address."""
    if not url or not re.match(r"https?://", url):
        return ""
    return f' <a href="{html.escape(url, quote=True)}">{html.escape(label, quote=False)}</a>'


def safe_cut(text, limit=LIMIT):
    if len(plain(text)) <= limit:  # Telegram counts visible text; link addresses do not count
        return text
    cut = text[:limit - 40]
    cut = cut[:cut.rfind("\n")] if "\n" in cut else cut
    cut = re.sub(r"<[^>]*$", "", cut)
    opened = re.findall(r"<(b|i|blockquote|code|a)(?:\s[^>]*)?>", cut)
    closed = re.findall(r"</(b|i|blockquote|code|a)>", cut)
    for tag in reversed(opened):
        if closed.count(tag) < opened.count(tag):
            cut += f"</{tag}>"
            opened.remove(tag)
    return cut + "\n…(shortened)"


def _post(fields):
    token = load_env().get("TELEGRAM_BOT_TOKEN")
    status, _, body = fetch("telegram", "https://api.telegram.org/bot" + token + "/sendMessage",
                            data=urllib.parse.urlencode(fields).encode(), tries=2)
    return json.loads(body).get("ok", False)


def send(text, html=True):
    env = load_env()
    token, chat = env.get("TELEGRAM_BOT_TOKEN"), env.get("TELEGRAM_CHAT_ID")
    if not token or not chat:
        return False, "Telegram not configured"
    fields = {"chat_id": chat, "text": safe_cut(text) if html else plain(text)[:LIMIT]}
    if html:
        fields["parse_mode"] = "HTML"
        fields["link_preview_options"] = json.dumps({"is_disabled": True})
    try:
        return _post(fields), ""
    except FetchError as e:
        if not html:
            return False, str(e)
        try:  # Telegram rejected the HTML: send the same content as plain text
            return _post({"chat_id": chat, "text": plain(text)[:LIMIT]}), f"HTML rejected ({e}), sent as plain text"
        except FetchError as e2:
            return False, str(e2)
