"""Paths, settings and the key loader. Keys come from .env and are never printed."""
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
DB_PATH = DATA / "tg.db"
LOG_PATH = DATA / "source_test.log"
LOCK_PATH = DATA / "collect.lock"
COMPANY_SNAPSHOTS = DATA / "companies"
AFM_RAW = DATA / "afm_detail"

AMS = ZoneInfo("Europe/Amsterdam")
UTC = timezone.utc
USER_AGENT = "TradingGenious/0.1 (personal research app)"

# Limits (the app's choices; see docs/backlog.md step 1 and docs/decisions.md)
FR_MONTHLY_CREDIT_STOP = 400
FR_MAX_PAGES = 3
FR_MAX_PAGES_FIRST_RUN = 5
AFM_WINDOW_DAYS = 60          # DateFrom window for the filtered AFM exports
AFM_DETAIL_PER_RUN = 20       # MAR 19 detail pages fetched per run
AFM_DETAIL_PAUSE = 3.0        # seconds between AFM detail pages
MARKETAUX_DAILY_LIMIT = 100
WATCHDOG_MINUTES = 90


def now_utc():
    return datetime.now(UTC)


def iso(dt):
    return dt.astimezone(UTC).isoformat(timespec="seconds")


def load_env():
    env = {}
    path = ROOT / ".env"
    if path.exists():
        for line in path.read_text().splitlines():
            if "=" in line and not line.lstrip().startswith("#"):
                k, v = line.split("=", 1)
                env[k.strip()] = v.strip().strip('"').strip("'")
    return env


def chat_ids(env=None):
    """Ilia's Telegram chats: TELEGRAM_CHAT_ID first, then TELEGRAM_EXTRA_CHAT_IDS (comma separated).
    Only Ilia's own accounts go here: the app is for his private use (docs/decisions.md, 1 December 2026)."""
    env = env if env is not None else load_env()
    ids = [env.get("TELEGRAM_CHAT_ID", "")] + env.get("TELEGRAM_EXTRA_CHAT_IDS", "").split(",")
    out = []
    for i in (x.strip() for x in ids):
        if i and i not in out:
            out.append(i)
    return out


def secret_values():
    """Values to scrub from any text before it is logged."""
    return [v for k, v in load_env().items()
            if v and len(v) >= 8 and k not in ("TELEGRAM_CHAT_ID", "TELEGRAM_EXTRA_CHAT_IDS")]
