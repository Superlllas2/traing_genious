"""Telegram messages to Ilia's own chats only (TELEGRAM_CHAT_ID plus TELEGRAM_EXTRA_CHAT_IDS). Never logs the token.

A message goes to every chat. Success means the main chat got it, so a caller that retries on failure
never sends the main chat a copy twice; a failed extra chat is reported in the second return value.

Messages use Telegram HTML. Text longer than Telegram's limit is never cut inside a tag: callers should
fit their content (see digest.py); as a last resort the text is cut at a line break and open tags are
closed. If Telegram rejects the HTML, the message is sent once more as plain text.
"""
import html
import json
import re
import urllib.parse

from .config import chat_ids, load_env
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


def _send_one(chat, text, html):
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


def send(text, html=True, chat=None):
    """Send to one chat (chat=...) or, by default, to all of Ilia's chats."""
    env = load_env()
    chats = [str(chat)] if chat else chat_ids(env)
    if not env.get("TELEGRAM_BOT_TOKEN") or not chats:
        return False, "Telegram not configured"
    main_ok, notes = False, []
    for i, c in enumerate(chats):
        ok, err = _send_one(c, text, html)
        if i == 0:
            main_ok = ok
            if err:
                notes.append(err)
        elif not ok or err:
            notes.append(f"extra chat {i}: {err or 'not delivered'}")
    return main_ok, "; ".join(notes)
