"""A sliding-window counter (ticket 26: C25, C30, C32): at most `limit` hits per key in the last
`seconds`. Kept in memory: the public demo runs one backend process, and a restart only forgets
recent attempts."""

import time
from collections import deque
from collections.abc import Callable


class SlidingWindow:
    def __init__(
        self,
        limit: int,
        seconds: float,
        clock: Callable[[], float] = time.monotonic,
        max_keys: int = 10_000,
    ) -> None:
        self.limit = limit
        self.seconds = seconds
        self._clock = clock
        self._max_keys = max_keys  # past this, keys without a hit in the window are dropped
        self._hits: dict[str, deque[float]] = {}

    def __len__(self) -> int:
        """How many keys are kept."""
        return len(self._hits)

    def _recent(self, key: str) -> deque[float]:
        hits = self._hits.get(key, deque())
        oldest = self._clock() - self.seconds
        while hits and hits[0] <= oldest:
            hits.popleft()
        return hits

    def full(self, key: str) -> bool:
        """Whether `key` reached its limit (a further hit would be refused)."""
        hits = self._recent(key)
        if not hits:  # never keep a key that has nothing left to count
            self._hits.pop(key, None)
        return len(hits) >= self.limit

    def record(self, key: str) -> None:
        hits = self._recent(key)
        hits.append(self._clock())
        self._hits[key] = hits
        if len(self._hits) > self._max_keys:
            self._forget_idle()

    def _forget_idle(self) -> None:
        """Drop every key whose last hit is older than the window (it counts nothing)."""
        oldest = self._clock() - self.seconds
        for key in [k for k, hits in self._hits.items() if hits[-1] <= oldest]:
            del self._hits[key]

    def hit(self, key: str) -> bool:
        """Count one hit and say whether it is allowed; a refused hit is not counted."""
        if self.full(key):
            return False
        self.record(key)
        return True

    def clear(self) -> None:
        self._hits.clear()
