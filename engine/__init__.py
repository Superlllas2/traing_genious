"""Trading Genious engine: intake, storage and alerts.

Version zero runs as a cron job (`python3 -m engine.collect`). Every source is a
small reader in `engine/sources/` with the same interface, so sources can be
added or swapped without touching the rest (see docs/roadmap.md).
"""
