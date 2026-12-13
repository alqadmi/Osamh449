from datetime import datetime, timezone
from threading import Lock

from .config import settings


class Points:
    def __init__(self):
        self._l = Lock()
        self._day = self._t()
        self._used = 0

    @staticmethod
    def _t():
        return datetime.now(timezone.utc).date()

    def _roll(self):
        if self._day != self._t():
            self._day, self._used = self._t(), 0

    def left(self):
        with self._l:
            self._roll()
            return max(settings.daily_limit - self._used, 0)

    def consume(self, n=None):
        n = settings.point_cost if n is None else n
        with self._l:
            self._roll()
            if settings.daily_limit - self._used < n:
                return False
            self._used += n
            return True


points = Points()
