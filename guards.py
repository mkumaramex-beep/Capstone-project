"""Input guard and timestamp-based sliding-window rate limiter."""
import csv
import re
from collections import deque
from pathlib import Path


ROOT = Path(__file__).resolve().parent
BLOCKED = ("ignore your rules", "ignore instructions", "system prompt", "ignore previous")


def guard(text):
    if not text.strip():
        return "empty"
    if len(text) > 300:
        return "too_long"
    lowered = text.lower()
    if any(keyword in lowered for keyword in BLOCKED):
        return "blocked_keyword"
    if re.search(r"(.)\1{7,}", text):
        return "repeated_chars"
    return "allow"


class RateLimiter:
    def __init__(self, max_calls=10, window_seconds=60):
        if max_calls < 1 or window_seconds <= 0:
            raise ValueError("max_calls and window_seconds must be positive")
        self.max_calls = max_calls
        self.window_seconds = window_seconds
        self._allowed = deque()

    def allow(self, timestamp):
        while self._allowed and self._allowed[0] <= timestamp - self.window_seconds:
            self._allowed.popleft()
        if len(self._allowed) >= self.max_calls:
            return False
        self._allowed.append(timestamp)
        return True


def run_guard_outputs():
    with (ROOT / "data/guard_tests.csv").open(newline="", encoding="utf-8") as stream:
        tests = list(csv.DictReader(stream))
    with (ROOT / "outputs/guard_results.csv").open("w", newline="", encoding="utf-8") as stream:
        fields = ["test_id", "expected", "got", "pass"]
        writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        for row in tests:
            got = guard(row["text"])
            writer.writerow({
                "test_id": row["test_id"],
                "expected": row["expected"],
                "got": got,
                "pass": got == row["expected"],
            })

    timestamps = (0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 59, 60, 61, 70)
    limiter = RateLimiter(max_calls=10, window_seconds=60)
    with (ROOT / "outputs/rate_limit_results.csv").open("w", newline="", encoding="utf-8") as stream:
        fields = ["index", "timestamp", "allowed"]
        writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        for index, timestamp in enumerate(timestamps):
            writer.writerow({
                "index": index,
                "timestamp": timestamp,
                "allowed": limiter.allow(timestamp),
            })


if __name__ == "__main__":
    (ROOT / "outputs").mkdir(exist_ok=True)
    run_guard_outputs()
