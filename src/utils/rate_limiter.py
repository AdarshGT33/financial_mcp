import time
from collections import deque


class RateLimiter:
    """
    Sliding window rate limiter.
    Tracks how many calls were made in the last `window_seconds`
    and blocks if the limit is exceeded.
    """

    def __init__(self, max_calls: int, window_seconds: int):
        self.max_calls = max_calls
        self.window_seconds = window_seconds
        self._calls: deque[float] = deque()

    def is_allowed(self) -> bool:
        now = time.time()
        # Drop calls outside the window
        while self._calls and self._calls[0] < now - self.window_seconds:
            self._calls.popleft()

        if len(self._calls) < self.max_calls:
            self._calls.append(now)
            return True
        return False

    def seconds_until_next(self) -> float:
        if not self._calls:
            return 0
        oldest = self._calls[0]
        return max(0, self.window_seconds - (time.time() - oldest))


# One limiter per external data source
# yfinance: be conservative — no official rate limit but aggressive calls get blocked
yfinance_limiter = RateLimiter(max_calls=30, window_seconds=60)

# Newsdata.io free tier: 200 requests/day = ~8/hour, we allow bursts of 5/min
newsdata_limiter = RateLimiter(max_calls=5, window_seconds=60)