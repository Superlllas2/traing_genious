"""Source readers. Each module has NAME, due(now_ams, state) and run(ctx) -> number of new items.

The collector builds `ctx` (engine.collect.Ctx): ctx.con, ctx.source, ctx.seen (our first seen time
for this run), ctx.prev_poll (last successful poll of this source), ctx.backfill (True on the first
successful run of a source), and counters ctx.calls, ctx.credits, ctx.http_status, ctx.note.
"""
from datetime import timedelta


def is_day(now_ams, start=7, end=22):
    return start <= now_ams.hour < end


def interval_due(now_ams, state, day_minutes, night_minutes, day_start=7, day_end=22):
    """Due when enough time passed since the last attempt (2 minutes slack for the 15 minute cron)."""
    from datetime import datetime
    last = state.get("last_attempt")
    if not last:
        return True
    minutes = day_minutes if is_day(now_ams, day_start, day_end) else night_minutes
    gap = now_ams - datetime.fromisoformat(last).astimezone(now_ams.tzinfo)
    return gap >= timedelta(minutes=minutes - 2)
