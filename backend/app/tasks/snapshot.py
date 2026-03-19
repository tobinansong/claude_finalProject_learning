"""Background task: periodic portfolio snapshots."""

from __future__ import annotations

import asyncio
import logging

logger = logging.getLogger(__name__)


async def snapshot_loop(take_snapshot_fn, interval: float = 30.0) -> None:
    """Record portfolio total value every `interval` seconds.

    Args:
        take_snapshot_fn: Callable that records a snapshot (no args).
        interval: Seconds between snapshots.
    """
    logger.info("Portfolio snapshot task started (interval=%.0fs)", interval)
    while True:
        await asyncio.sleep(interval)
        try:
            take_snapshot_fn()
        except Exception:
            logger.exception("Error recording portfolio snapshot")
