"""Polite HTTP: one request a second per source, back off on 429 and 5xx,
and never let a key reach a log line or an exception message."""
import re
import time
import urllib.error
import urllib.request

from .config import USER_AGENT, secret_values

_last_call = {}


class FetchError(Exception):
    def __init__(self, status, message):
        super().__init__(message)
        self.status = status


class Blocked(FetchError):
    """The source refused us (403, 429 or a challenge page). The reader stops and Ilia is told at once."""


def scrub(text):
    text = re.sub(r"(api_token|token|key|apikey|api_key)=[^&\s\"']+", r"\1=***", str(text), flags=re.I)
    text = re.sub(r"/bot[0-9]+:[A-Za-z0-9_-]+", "/bot***", text)
    for s in secret_values():
        text = text.replace(s, "***")
    return text


def fetch(source, url, headers=None, data=None, min_interval=1.0, tries=3, timeout=60):
    """Return (status, headers, body bytes). Raises FetchError with a scrubbed message."""
    wait = 20
    for attempt in range(tries):
        gap = time.monotonic() - _last_call.get(source, 0)
        if gap < min_interval:
            time.sleep(min_interval - gap)
        _last_call[source] = time.monotonic()
        req = urllib.request.Request(url, data=data, headers={"User-Agent": USER_AGENT, **(headers or {})})
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.status, dict(r.headers), r.read()
        except urllib.error.HTTPError as e:
            if (e.code == 429 or e.code >= 500) and attempt < tries - 1:
                time.sleep(wait)
                wait *= 3
                continue
            raise FetchError(e.code, scrub(f"HTTP {e.code}"))
        except Exception as e:
            if attempt < tries - 1:
                time.sleep(wait)
                wait *= 3
                continue
            raise FetchError(0, scrub(f"{type(e).__name__}"))
    raise FetchError(0, "no answer")
