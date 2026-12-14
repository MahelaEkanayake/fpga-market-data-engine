#!/usr/bin/env python3
"""PROT-008: configured active stream-session validation through OrderBook."""
from pathlib import Path
import sys

from common import (
    REPO_ROOT, load_json, vector_dir, serialize_with_project,
    reference_payload, require, main_guard,
)

sys.path.insert(0, str(REPO_ROOT))
from software.reference_engine import (  # noqa: E402
    EventError, EventStatus, NormalizedEvent, OrderBook,
)


def to_model_event(event: dict) -> NormalizedEvent:
    return NormalizedEvent(
        event_type=event["event_type"],
        order_id=event["order_reference_number"],
        new_order_id=event["new_order_reference_number"],
        side=event["side"],
        price=event["price"],
        quantity=event["quantity"],
        execution_price=event["execution_price"],
        match_number=event["match_number"],
        event_flags=event["event_flags"],
        feed_sequence_number=event["feed_sequence_number"],
        exchange_timestamp=event["exchange_timestamp"],
        session_id=event["internal_stream_session_id"],
    )


def run() -> str:
    vector = load_json(vector_dir("prot008") / "prot008_session_validation.json")
    active = vector["active_stream_session_id"]
    book = OrderBook(expected_session_id=active)
    accepted = 0
    rejected = 0

    for case in vector["events"]:
        event = case["input"]
        payload = reference_payload(event)
        require((payload & 0xFFFFFFFF) == event["internal_stream_session_id"],
                f"{case['event_id']}: session ID is not in the low 32 payload bits")
        serialize_with_project(event)

        before = book.get_snapshot()
        result = book.apply_event(to_model_event(event))
        if case["expected"] == "ACCEPT":
            require(result.status is EventStatus.APPLIED,
                    f"{case['event_id']}: configured OrderBook did not apply matching session; got {result.status.value}")
            require(result.error_code is None,
                    f"{case['event_id']}: accepted event unexpectedly has error {result.error_code}")
            require(result.feed_sequence_number == event["feed_sequence_number"],
                    f"{case['event_id']}: feed sequence metadata was not preserved")
            accepted += 1
        else:
            require(result.status is EventStatus.REJECTED,
                    f"{case['event_id']}: mismatched session was not rejected; got {result.status.value}")
            require(result.error_code is EventError.SESSION_MISMATCH,
                    f"{case['event_id']}: expected SESSION_MISMATCH, got {result.error_code}")
            require(book.get_snapshot() == before,
                    f"{case['event_id']}: rejected session event mutated the order book")
            require(book.book_valid,
                    f"{case['event_id']}: deterministic session mismatch invalidated the book")
            rejected += 1

    require(accepted == 2 and rejected == 2,
            f"expected 2 active-session accepts and 2 mismatches; got {accepted}/{rejected}")
    require(book.active_order_count == 2 and book.check_invariants() == [],
            "configured-session book state or invariants are incorrect after test sequence")

    # A disabled expected-session configuration deliberately performs no epoch comparison.
    unconfigured = OrderBook()
    arbitrary = vector["events"][2]["input"]
    result = unconfigured.apply_event(to_model_event(arbitrary))
    require(result.status is EventStatus.APPLIED,
            "OrderBook without expected_session_id must not enforce a session equality gate")

    return (
        f"configured OrderBook API: {accepted} active-session events applied; "
        f"{rejected} stale/future events rejected with SESSION_MISMATCH and no mutation; "
        "unconfigured-session behavior checked"
    )


if __name__ == "__main__":
    raise SystemExit(main_guard("PROT-008", run))
