"""Synthetic VAD events. No microphone, credentials or recordings required."""
from unittest import TestCase
from unittest.mock import Mock

from streaming.turns import SpeechProvider, TurnGate, TurnSpeech


class PlaybackTests(TestCase):
    def setUp(self):
        self.gate = TurnGate()

    def test_no_voice_yet(self):
        self.assertEqual(self.gate.decide(0, 0), "play")

    def test_pause_and_resumption(self):
        self.gate.observe(1, 0.9)
        self.assertEqual(self.gate.decide(1.8, 1.8), "wait")
        self.gate.observe(2, 0.9)
        self.gate.observe(2.2, 0.01)
        self.assertEqual(self.gate.decide(2.9, 1.8), "wait")
        self.assertEqual(self.gate.decide(3.2, 1.8), "play")

    def test_acknowledgement_vs_sustained_voice(self):
        for i in range(10):
            self.gate.last_play = i / 10 - 0.08
            self.gate.observe(i / 10, 0.9)
            action = self.gate.decide(i / 10, i / 10)
            self.assertEqual(action, "play" if i < 8 else "drop")

    def test_a_short_acknowledgement_ends_without_a_drop(self):
        self.gate.observe(1, 0.9)
        self.gate.observe(1.1, 0.8)
        for i in range(11, 22):
            self.gate.last_play = i / 10 - 0.1
            self.assertEqual(self.gate.decide(i / 10, i / 10), "play")

    def test_new_speech_makes_pending_reply_stale(self):
        for i in range(6):
            self.gate.observe(i / 10, 0.9)
        self.assertEqual(self.gate.decide(0.5, 0), "drop")

    def test_waiting_is_bounded_even_with_gaps(self):
        for now in [0, 0.6, 1.2, 1.8]:
            self.gate.observe(now, 0.9)
            self.assertEqual(self.gate.decide(now, 0), "wait")
        self.assertEqual(self.gate.decide(2, 0), "drop")

    def test_background_noise_does_not_delay_playback(self):
        self.gate.observe(0, 0.5)
        self.gate.observe(1, 0.49)
        self.assertEqual(self.gate.decide(1.15, 0.2), "play")

    def test_interrupted_text_does_not_leak_into_next_reply(self):
        provider = Mock(spec=SpeechProvider)
        speech = TurnSpeech(provider)
        speech.feed_text("before")
        speech.yield_turn()
        speech.feed_text("stale")
        speech.turn_complete()
        speech.feed_text("fresh")
        speech.turn_complete()
        provider.interrupt.assert_called_once_with()
        provider.turn_complete.assert_called_once_with()
        self.assertEqual(
            [call.args[0] for call in provider.feed_text.call_args_list],
            ["before", "fresh"],
        )
