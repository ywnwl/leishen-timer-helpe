from dataclasses import dataclass


PRESETS_SECONDS = {
    "30m": 30 * 60,
    "1h": 60 * 60,
    "2h": 2 * 60 * 60,
}


@dataclass
class CountdownState:
    deadline: float | None = None

    def start(self, seconds: int, now: float) -> None:
        if seconds <= 0:
            raise ValueError("seconds must be positive")
        self.deadline = now + seconds

    def cancel(self) -> None:
        self.deadline = None

    def is_active(self) -> bool:
        return self.deadline is not None

    def remaining_seconds(self, now: float) -> int:
        if self.deadline is None:
            return 0
        remaining = int(round(self.deadline - now))
        return max(0, remaining)

    def is_expired(self, now: float) -> bool:
        return self.deadline is not None and now >= self.deadline
