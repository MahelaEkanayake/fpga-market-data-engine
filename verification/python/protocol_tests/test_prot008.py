#!/usr/bin/env python3
"""PROT-008: internal stream-session acceptance reference check."""
from common import load_json, vector_dir, serialize_with_project, reference_payload, require, main_guard

def run():
    path = vector_dir("prot008") / "prot008_session_validation.json"
    vector = load_json(path)
    active = vector["active_stream_session_id"]
    accepted = []
    for case in vector["events"]:
        event = case["input"]
        # Verify that the session value survives serialization in the defined low 32 bits.
        payload = reference_payload(event)
        require((payload & 0xFFFFFFFF) == event["internal_stream_session_id"],
                f"{case['event_id']}: reference payload session field mismatch")
        serialize_with_project(event)
        outcome = "ACCEPT" if event["internal_stream_session_id"] == active else "REJECT"
        require(outcome == case["expected"],
                f"{case['event_id']}: expected {case['expected']}, got {outcome}")
        accepted.append(outcome)
    require(accepted == ["ACCEPT", "ACCEPT", "REJECT", "REJECT"],
            "active/stale/unexpected session decision sequence mismatch")
    return f"{accepted.count('ACCEPT')} active-session events accepted; {accepted.count('REJECT')} stale/unexpected events rejected by reference rule"

if __name__ == "__main__":
    raise SystemExit(main_guard("PROT-008", run))
