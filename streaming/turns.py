"""Playback decisions from the voice-chat integration.

All timestamps are seconds on the same monotonic clock. The caller passes
only the other speaker's voice activity score, not the mixed output.
"""
from __future__ import annotations

from typing import Literal, Protocol


class TurnGate:
    """One gate per session. Mark playback on each emitted audio chunk."""

    def __init__(self) -> None:
        self.last_voice = self.last_play = float("-inf")
        self.since: float | None = None

    def observe(self, now: float, probability: float) -> None:
        if probability >= 0.5:
            if now - self.last_voice > 0.22:
                self.since = now
            self.last_voice = now

    def decide(self, now: float, pending: float) -> Literal["wait", "play", "drop"]:
        """pending is when the current audio chunk first became ready."""
        quiet = now - self.last_voice
        sustained = self.since is not None and quiet < 0.22
        if now - self.last_play < 0.25:
            # A brief acknowledgement should not interrupt a sentence.
            if sustained and self.last_voice - self.since >= 0.8:
                return "drop"
        elif quiet < 1.15:
            if now - pending >= 2 or (
                sustained and self.last_voice - max(self.since, pending) >= 0.5
            ):
                return "drop"
            return "wait"
        return "play"


class SpeechProvider(Protocol):
    def feed_text(self, text: str) -> None: ...
    def turn_complete(self) -> None: ...
    def interrupt(self) -> None: ...


class TurnSpeech:
    """Suppress late text from an interrupted response until its end marker."""

    def __init__(self, provider: SpeechProvider) -> None:
        self.provider = provider
        self.open_turn = self.discard = False

    def feed_text(self, text: str) -> None:
        self.open_turn = True
        if not self.discard:
            self.provider.feed_text(text)

    def turn_complete(self) -> None:
        if not self.discard:
            self.provider.turn_complete()
        self.open_turn = self.discard = False

    def yield_turn(self) -> None:
        self.discard = self.open_turn
        self.provider.interrupt()
