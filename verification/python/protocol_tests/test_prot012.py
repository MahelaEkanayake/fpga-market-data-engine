#!/usr/bin/env python3
"""PROT-012: metadata endpoints, invalid boundaries and canonical round-trip."""
from __future__ import annotations

from common import (
    FIELD_LAYOUT, SERIALIZED_LENGTH, event_contract_errors, load_json,
    reference_payload, reference_serialize, serialize_with_project,
    require, vector_dir, main_guard,
)

from pathlib import Path
import sys
REPO_ROOT = Path(__file__).resolve().parents[3]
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


def decode_canonical_image(image: bytes) -> dict[str, int]:
    require(len(image) == SERIALIZED_LENGTH,
            f"canonical image must contain {SERIALIZED_LENGTH} bytes")
    require((image[-1] & 0x7F) == 0,
            "canonical image has non-zero low seven padding bits")
    payload = int.from_bytes(image, "big") >> 7
    decoded: dict[str, int] = {}
    remaining = payload
    for name, width in reversed(FIELD_LAYOUT):
        decoded[name] = remaining & ((1 << width) - 1)
        remaining >>= width
    require(remaining == 0, "decoded payload exceeds the defined 465-bit field layout")
    return {name: decoded[name] for name, _width in FIELD_LAYOUT}


def run() -> str:
    vector = load_json(vector_dir("prot012") / "prot012_metadata_boundaries.json")
    valid_count = 0
    invalid_count = 0
    round_trip_count = 0

    # Each valid endpoint must pass the independent oracle, production semantic
    # serializer and the configured OrderBook API, then survive image extraction.
    for case in vector["valid_cases"]:
        event = case["input"]
        require(event[case["field"]] == case["value"],
                f"{case['case_id']}: fixture field/value mismatch")
        errors = event_contract_errors(event)
        require(not errors, f"{case['case_id']}: independent oracle rejected valid endpoint: {errors}")

        expected_image = reference_serialize(event)
        actual_image = serialize_with_project(event)
        require(actual_image == expected_image,
                f"{case['case_id']}: production serializer differs from independent canonical image")
        decoded = decode_canonical_image(actual_image)
        require(decoded == event,
                f"{case['case_id']}: metadata or other normalized fields changed during encode/extract")
        round_trip_count += 1

        session = event["internal_stream_session_id"]
        book = OrderBook(expected_session_id=session)
        result = book.apply_event(to_model_event(event))
        require(result.status is EventStatus.APPLIED,
                f"{case['case_id']}: configured OrderBook rejected valid boundary: {result.status.value}")
        require(result.feed_sequence_number == event["feed_sequence_number"],
                f"{case['case_id']}: EventResult lost feed_sequence_number")
        require(book.active_order_count == 1 and book.book_valid,
                f"{case['case_id']}: valid boundary did not create exactly one active order")
        valid_count += 1

    # Invalid values must fail in all three semantic layers and preserve a
    # non-empty pre-existing book snapshot in the independent model.
    for index, case in enumerate(vector["invalid_cases"], start=1):
        event = case["input"]
        errors = event_contract_errors(event)
        require(bool(errors),
                f"{case['case_id']}: independent protocol oracle accepted an invalid metadata value")

        serializer_rejected = False
        try:
            serialize_with_project(event)
        except (KeyError, TypeError, ValueError):
            serializer_rejected = True
        require(serializer_rejected,
                f"{case['case_id']}: production semantic serializer accepted invalid metadata")

        book = OrderBook(expected_session_id=7)
        seed = NormalizedEvent(
            event_type=1, order_id=9900 + index, new_order_id=0, side=0,
            price=9900 + index, quantity=5, execution_price=0, match_number=0,
            event_flags=0, feed_sequence_number=1, exchange_timestamp=1, session_id=7,
        )
        seed_result = book.apply_event(seed)
        require(seed_result.status is EventStatus.APPLIED,
                f"{case['case_id']}: could not establish pre-existing book snapshot")
        before = book.get_snapshot()

        result = book.apply_event(to_model_event(event))
        require(result.status is EventStatus.REJECTED,
                f"{case['case_id']}: OrderBook did not reject invalid metadata: {result.status.value}")
        expected_error = EventError[case["expected_model_error"]]
        require(result.error_code is expected_error,
                f"{case['case_id']}: expected {expected_error.value}, got {result.error_code}")
        require(book.get_snapshot() == before,
                f"{case['case_id']}: rejected metadata event mutated the book")
        require(book.book_valid,
                f"{case['case_id']}: malformed metadata should be rejected without invalidating the book")
        invalid_count += 1

    # Feed sequence numbers preserve source context. Filtering can create
    # gaps, so the book model must not require selected-event contiguity.
    gap_check = vector["feed_sequence_gap_check"]
    gap_book = OrderBook(expected_session_id=gap_check["session_id"])
    gap_accepts = 0
    for offset, sequence in enumerate(gap_check["feed_sequence_numbers"], start=1):
        gap_event = {
            "event_type": 1,
            "order_reference_number": 1500 + offset,
            "new_order_reference_number": 0,
            "side": 0,
            "price": 15000 + offset,
            "quantity": 5,
            "execution_price": 0,
            "match_number": 0,
            "event_flags": 0,
            "feed_sequence_number": sequence,
            "exchange_timestamp": 1000 + offset,
            "internal_stream_session_id": gap_check["session_id"],
        }
        require(not event_contract_errors(gap_event),
                f"feed-sequence gap case {sequence}: independent oracle rejected valid event")
        image = serialize_with_project(gap_event)
        require(decode_canonical_image(image) == gap_event,
                f"feed-sequence gap case {sequence}: canonical field extraction mismatch")
        result = gap_book.apply_event(to_model_event(gap_event))
        require(result.status is EventStatus.APPLIED,
                f"feed-sequence gap case {sequence}: model rejected preserved source sequence")
        require(result.feed_sequence_number == sequence,
                f"feed-sequence gap case {sequence}: result did not preserve sequence metadata")
        gap_accepts += 1
    require(gap_accepts == 2 and gap_check["feed_sequence_numbers"][1] > gap_check["feed_sequence_numbers"][0] + 1,
            "feed-sequence gap scenario did not exercise a non-consecutive increasing sequence")

    config_rejections = 0
    for case in vector["invalid_session_configuration"]:
        rejected = False
        try:
            OrderBook(expected_session_id=case["value"])
        except ValueError:
            rejected = True
        require(rejected,
                f"{case['case_id']}: invalid expected_session_id configuration was accepted")
        config_rejections += 1

    require(valid_count == 6, f"expected six valid metadata endpoints, got {valid_count}")
    require(invalid_count == 10, f"expected ten invalid metadata cases, got {invalid_count}")
    require(config_rejections == 4,
            f"expected four invalid session configurations, got {config_rejections}")
    return (
        f"{valid_count} valid metadata endpoints accepted; {invalid_count} invalid values rejected "
        f"by oracle/serializer/model; {config_rejections} invalid session configurations rejected; "
        f"{round_trip_count} canonical field-extraction checks passed; "
        f"{gap_accepts} filtered-sequence gap events accepted"
    )


if __name__ == "__main__":
    raise SystemExit(main_guard("PROT-012", run))
