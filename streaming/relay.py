"""Single-owner model of the commentary relay's independent watchdog.

This module returns decisions. The caller manages real sockets and schedules
checks independently of the worker that polls for game state.
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class Status:
    # Missing or incomplete observations must never trigger a disconnect.
    game_running: bool = False
    stream_running: bool = False
    client_connected: bool = False
    input_pending: bool = False
    audio_playing: bool = False
    paused: bool = False
    ending: bool = False


@dataclass
class Relay:
    interval: float
    last_poll: float
    generation: int = 1
    reconnect_after: float = float("-inf")
    reconnecting: bool = False
    recoveries: int = 0

    def __post_init__(self) -> None:
        if self.interval <= 0:
            raise ValueError("interval must be positive")

    def accepts(self, generation: int) -> bool:
        return generation == self.generation

    def poll(self, now: float, generation: int) -> None:
        if self.accepts(generation):
            self.last_poll = now

    def check_stall(self, now: float, status: Status) -> int | None:
        """Return the old connection to close, or None. Time is monotonic."""
        if now - self.last_poll < max(20, 3 * self.interval):
            return None
        if now < self.reconnect_after:
            return None
        if not (status.game_running and status.stream_running and status.client_connected):
            return None
        if status.paused or status.ending or status.audio_playing or status.input_pending:
            return None

        retired = self.generation
        self.generation += 1
        self.last_poll = now
        self.reconnect_after = now + 90
        self.reconnecting = True
        return retired

    def delivered(self, generation: int) -> bool:
        """Filter stale output and count recovery only on the first new delivery."""
        if not self.accepts(generation):
            return False
        if self.reconnecting:
            self.recoveries += 1
            self.reconnecting = False
        return True
