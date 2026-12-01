"""Send plain text messages to Ilia's Telegram chat only.

Usage: python3 scripts/telegram_send.py FILE [FILE ...]
Each file is sent as one message. Keys come from .env and are never printed.
"""
import json
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def load_env():
    env = {}
    for line in (ROOT / ".env").read_text().splitlines():
        if "=" in line and not line.lstrip().startswith("#"):
            k, v = line.split("=", 1)
            env[k.strip()] = v.strip().strip('"').strip("'")
    return env


def send(text, env):
    data = urllib.parse.urlencode({"chat_id": env["TELEGRAM_CHAT_ID"], "text": text}).encode()
    url = "https://api.telegram.org/bot" + env["TELEGRAM_BOT_TOKEN"] + "/sendMessage"
    try:
        with urllib.request.urlopen(urllib.request.Request(url, data=data), timeout=30) as r:
            return json.loads(r.read()).get("ok", False), ""
    except urllib.error.HTTPError as e:
        return False, f"HTTP {e.code}"
    except Exception as e:  # never print the URL, it holds the token
        return False, type(e).__name__


if __name__ == "__main__":
    env = load_env()
    failed = 0
    for f in sys.argv[1:]:
        ok, err = send(Path(f).read_text(), env)
        print(f, "sent" if ok else "FAILED " + err)
        failed += not ok
        time.sleep(1)
    sys.exit(1 if failed else 0)
