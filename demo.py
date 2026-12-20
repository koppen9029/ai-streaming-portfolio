"""Run the two examples with synthetic events and a virtual clock."""
from streaming.turns import TurnGate
from streaming.relay import Relay, Status


def conversation():
    gate = TurnGate()
    pending = 0.10
    # The partner resumes after a short pause. The queued reply is now stale.
    for now in [0.0, 0.10, 0.25, 0.40, 0.55, 0.70, 0.85]:
        if now != 0.10:
            gate.observe(now, 0.92)
        if now >= pending:
            decision = gate.decide(now, pending)
            print(f"{now:5.2f}s  reply A -> {decision}")
            if decision == "drop":
                break
    print(f" 2.10s  reply B -> {gate.decide(2.10, 2.10)}")


def commentary():
    relay = Relay(interval=5, last_poll=0)
    live = Status(game_running=True, stream_running=True, client_connected=True)
    old = relay.generation
    for now in [19, 21]:
        connection = relay.check_stall(now, live)
        print(f"{now:5.2f}s  retire connection -> {connection}")
    print(f"        accept stale output -> {relay.delivered(old)}")
    relay.poll(22, relay.generation)
    print(f"22.00s  accept fresh output -> {relay.delivered(relay.generation)}")
    print(f"        recoveries -> {relay.recoveries}")


if __name__ == "__main__":
    print("[Playback gate]")
    conversation()
    print("\n[Commentary relay]")
    commentary()
