"""One background thread for every periodic job of the web server (SPEC-031 R25).

Jobs register a name, an interval and a callable. Short jobs (the per-minute study folder pass) run
again after their interval; long jobs (`persist=True`, e.g. the weekly database check) remember their
last run in `DATA_DIR/state/scheduler.json`, so a restart does not run them again early. A failing
job is logged and never stops the others. The clock is injectable so tests need no waiting.
"""

from __future__ import annotations

import json
import logging
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)


@dataclass
class _Job:
    """A registered periodic job."""

    name: str
    interval: float
    run: Callable[[], Any]
    persist: bool
    last_run: float | None = None


class BackgroundScheduler:
    """Run registered jobs when they are due, in one daemon thread."""

    def __init__(self, state_path: Path, clock: Callable[[], float] = time.time, tick: float = 5.0) -> None:
        """Bind where long-job run times are kept, the clock and how often to look for due jobs.

        Args:
            state_path: JSON file keeping the last run of persisted jobs.
            clock: Returns the current time in seconds (tests pass a fake).
            tick: Seconds between checks in the background thread.
        """
        self.state_path = state_path
        self.clock = clock
        self.tick = tick
        self._jobs: list[_Job] = []
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None
        self._lock = threading.Lock()

    def add(self, name: str, interval: float, run: Callable[[], Any], persist: bool = False) -> None:
        """Register a job; it is due at once unless a persisted last run says otherwise.

        Args:
            name: Unique job name (also the key in the state file).
            interval: Seconds between runs.
            run: The job; exceptions are logged.
            persist: Remember the last run across restarts.
        """
        last = self._load().get(name) if persist else None
        self._jobs.append(_Job(name, interval, run, persist, float(last) if last is not None else None))

    def _load(self) -> dict[str, Any]:
        """Read the state file (empty when missing or unreadable).

        Returns:
            Job name -> last run time.
        """
        try:
            data = json.loads(self.state_path.read_text(encoding="utf-8"))
            return data if isinstance(data, dict) else {}
        except (OSError, ValueError):
            return {}

    def _save(self, job: _Job) -> None:
        """Record a persisted job's last run.

        Args:
            job: The job that just ran.
        """
        data = self._load()
        data[job.name] = job.last_run
        self.state_path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.state_path.with_name(self.state_path.name + ".tmp")
        tmp.write_text(json.dumps(data, indent=2), encoding="utf-8")
        tmp.replace(self.state_path)

    def run_due(self) -> list[str]:
        """Run every job whose interval has passed.

        Returns:
            Names of the jobs that ran.
        """
        ran: list[str] = []
        with self._lock:
            for job in self._jobs:
                now = self.clock()
                if job.last_run is not None and now - job.last_run < job.interval:
                    continue
                job.last_run = now
                try:
                    job.run()
                except Exception:
                    logger.exception("Background job failed name=%s", job.name)
                if job.persist:
                    self._save(job)
                ran.append(job.name)
        return ran

    def start(self) -> None:
        """Start the background thread (no-op when already running)."""
        if self._thread and self._thread.is_alive():
            return
        self._stop.clear()
        self._thread = threading.Thread(target=self._loop, name="background-scheduler", daemon=True)
        self._thread.start()
        logger.info("Background scheduler started jobs=%s", [j.name for j in self._jobs])

    def stop(self) -> None:
        """Ask the thread to finish and wait briefly for it."""
        self._stop.set()
        if self._thread is not None:
            self._thread.join(timeout=5)
        logger.info("Background scheduler stopped")

    def _loop(self) -> None:
        """Run due jobs until stopped."""
        while not self._stop.is_set():
            self.run_due()
            self._stop.wait(self.tick)
