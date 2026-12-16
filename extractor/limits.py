"""Keeps one visitor (or a bot) from spending the OpenAI budget. Counts live in memory, so
they are per server instance and reset on a cold start. The real ceiling is the monthly
budget set on the OpenAI project."""

import threading
from collections import defaultdict, deque
from datetime import date
from time import monotonic

from extractor import config


class RateLimiter:
    def __init__(self, hourly=config.HOURLY_LIMIT, daily=config.DAILY_LIMIT, clock=monotonic):
        self.hourly = hourly
        self.daily = daily
        self.clock = clock
        self._lock = threading.Lock()
        self._hits = defaultdict(deque)
        self._day = date.today()
        self._today = 0

    def allow(self, key):
        """True and counts the run, or False when this key or the instance is over its limit."""
        now = self.clock()
        with self._lock:
            if self._day != date.today():
                self._day, self._today = date.today(), 0
            if self.daily and self._today >= self.daily:
                return False
            hits = self._hits[key]
            while hits and now - hits[0] > 3600:
                hits.popleft()
            if self.hourly and len(hits) >= self.hourly:
                return False
            hits.append(now)
            self._today += 1
            return True
