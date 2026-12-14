#!/usr/bin/env python3
"""PROT-011: event-specific negative coverage at the normalized-event boundary."""
from __future__ import annotations

import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from common import (  # noqa: E402
    event_contract_errors,
    load_vectors,
    main_guard,
    require,
    serialize_with_project,
)
from software.reference_engine import (  # noqa: E402
    EventStatus,
    NormalizedEvent,
    OrderBook,
)


FIELD_MAP = {
    "event_type": "event_type",
    "order_reference_number": "order_id",
    "new_order_reference_number": "new_order_id",
    "side": "side",
    "price": "price",
    "quantity": "quantity",
    "execution_price": "execution_price",
    "match_number": "match_number",
    "event_flags": "event_flags",
    "feed_sequence_number": "feed_sequence_number",
    "exchange_timestamp": "exchange_timestamp",
    "internal_stream_session_id": "session_id",
}


def to_model_event(payload: dict) -> NormalizedEvent:
    return NormalizedEvent(**{FIELD_MAP[key]: value for key, value in payload.items()})


def make_seeded_book() -> OrderBook:
    book = OrderBook()
    seed = NormalizedEvent(
        event_type=1,
        order_id=90001,
        new_order_id=0,
        side=0,
        price=100_000,
        quantity=10,
        feed_sequence_number=1,
        exchange_timestamp=1,
        session_id=1,
    )
    result = book.apply_event(seed)
    require(result.status is EventStatus.APPLIED, "reference model could not prepare the seed book")
    return book


def run() -> str:
    cases = load_vectors("prot011")
    for path, vector in cases:
        test_id = vector["test_id"]
        payload = vector["input"]

        # Independent protocol oracle: checks the documented event contract.
        oracle_errors = event_contract_errors(payload)
        require(bool(oracle_errors), f"{test_id}: independent protocol oracle accepted malformed event")
        oracle_text = "; ".join(oracle_errors)
        require(
            vector["expected_oracle_error_fragment"] in oracle_text,
            f"{test_id}: oracle did not report expected field violation: {oracle_errors}",
        )

        # Production acceptance boundary: semantic validation must reject it.
        try:
            serialize_with_project(payload)
        except ValueError as exc:
            require(
                vector["expected_production_error_fragment"] in str(exc),
                f"{test_id}: production validator reported the wrong violation: {exc}",
            )
        else:
            require(False, f"{test_id}: production semantic serializer accepted malformed event")

        # Independent logical book model: reject before modifying an existing book.
        book = make_seeded_book()
        before = book.get_snapshot()
        result = book.apply_event(to_model_event(payload))
        require(
            result.status is EventStatus.REJECTED,
            f"{test_id}: reference model status was {result.status}, expected REJECTED",
        )
        require(
            result.error_code is not None and result.error_code.name == vector["expected_model_error"],
            f"{test_id}: reference model error was {result.error_code}, "
            f"expected {vector['expected_model_error']}",
        )
        require(
            book.get_snapshot() == before,
            f"{test_id}: invalid event changed the order book",
        )
        print(f"{test_id}: PASS — oracle, semantic validator and no-mutation model check")

    return f"{len(cases)} event-specific invalid cases rejected; reference book unchanged for every case"


if __name__ == "__main__":
    raise SystemExit(main_guard("PROT-011", run))
