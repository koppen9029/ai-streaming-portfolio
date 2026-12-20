from dataclasses import replace
from unittest import TestCase

from streaming.relay import Relay, Status

LIVE = Status(game_running=True, stream_running=True, client_connected=True)


class RelayTests(TestCase):
    def setUp(self):
        self.relay = Relay(interval=5, last_poll=0)

    def test_healthy_poll_resets_clock(self):
        self.relay.poll(18, 1)
        self.assertIsNone(self.relay.check_stall(20, LIVE))
        self.assertEqual(self.relay.check_stall(38, LIVE), 1)

    def test_long_poll_interval_extends_timeout(self):
        relay = Relay(interval=12, last_poll=0)
        self.assertIsNone(relay.check_stall(35.9, LIVE))
        self.assertEqual(relay.check_stall(36, LIVE), 1)

    def test_no_disconnect_without_an_idle_running_session(self):
        for field in Status.__dataclass_fields__:
            with self.subTest(field=field):
                guarded = replace(LIVE, **{field: not getattr(LIVE, field)})
                self.assertIsNone(self.relay.check_stall(25, guarded))
                self.assertEqual(self.relay.generation, 1)

    def test_missing_state_skips_recovery(self):
        self.assertIsNone(self.relay.check_stall(50, Status()))

    def test_cooldown_prevents_a_reconnect_loop(self):
        self.assertEqual(self.relay.check_stall(20, LIVE), 1)
        self.assertIsNone(self.relay.check_stall(109.9, LIVE))
        self.assertEqual(self.relay.check_stall(110, LIVE), 2)

    def test_late_poll_cannot_extend_new_lease(self):
        self.relay.check_stall(20, LIVE)
        self.relay.poll(105, 1)
        self.assertEqual(self.relay.check_stall(110, LIVE), 2)

    def test_recovery_counts_only_first_fresh_delivery(self):
        self.relay.check_stall(21, LIVE)
        self.assertFalse(self.relay.delivered(1))
        self.assertEqual(self.relay.recoveries, 0)
        self.assertTrue(self.relay.delivered(2))
        self.assertTrue(self.relay.delivered(2))
        self.assertEqual(self.relay.recoveries, 1)

    def test_invalid_interval(self):
        with self.assertRaises(ValueError):
            Relay(interval=0, last_poll=0)
