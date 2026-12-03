"""Bounded FIFO admission for camera inference workers.

The detector retains its lock for preview, model switching and prediction. This
gate schedules only camera worker calls and stores tickets, never video data.
"""

from collections import deque
import threading
import time


class InferenceAdmission:
    """Admit one camera request at a time in FIFO order."""

    def __init__(self, max_waiting: int = 16) -> None:
        if max_waiting < 1:
            raise ValueError("max_waiting must be positive")
        self._condition = threading.Condition()
        self._waiting: deque[object] = deque()
        self._active = False
        self._max_waiting = max_waiting

    @property
    def waiting_count(self) -> int:
        """Return the number of camera requests waiting for their turn."""
        with self._condition:
            return len(self._waiting)

    def acquire(self, timeout: float = 0.08) -> bool:
        """Take a turn within the time budget or remove the expired ticket."""
        deadline = time.monotonic() + timeout
        with self._condition:
            if len(self._waiting) >= self._max_waiting:
                return False
            ticket = object()
            self._waiting.append(ticket)
            while self._active or self._waiting[0] is not ticket:
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    self._waiting.remove(ticket)
                    self._condition.notify_all()
                    return False
                self._condition.wait(remaining)
            self._waiting.popleft()
            self._active = True
            return True

    def release(self) -> None:
        """Complete the current turn and let the next eligible worker run."""
        with self._condition:
            self._active = False
            self._condition.notify_all()

