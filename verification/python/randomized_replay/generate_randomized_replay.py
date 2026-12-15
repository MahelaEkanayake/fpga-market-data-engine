#!/usr/bin/env python3
"""Generate or check the frozen M0.3.4 randomized order-book replay corpus.

Normal regression regenerates the expected corpus in memory for comparison; it does not invoke this generator with the `--write` option. Use --check to prove that the
committed corpus is byte-identical to deterministic regeneration. Use --write
only after an intentional, reviewed change to the algorithm or reference model.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[3]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from software.reference_engine import EventStatus, EventType, NormalizedEvent, OrderBook
from verification.python.randomized_replay.random_stream import (
    ALGORITHM_ID,
    ALGORITHM_VERSION,
    SHA256CounterStream,
    verify_known_answers,
)

CORPUS_PATH = REPO_ROOT / "verification/vectors/reference_model_vectors/randomized_order_book_v1.json"
SEED_LENGTHS = ((20261214, 100), (20261215, 1000), (20261216, 10000))
MAX_ACTIVE_ORDERS = 32
SESSION_ID = 0x4D30334
PRICE_MIN = 9900
PRICE_MAX = 10100


def _event_json(
    event_type: EventType,
    order_id: int,
    new_order_id: int,
    side: int,
    price: int,
    quantity: int,
    sequence: int,
    timestamp: int,
) -> dict[str, int]:
    return {
        "event_type": int(event_type),
        "order_reference_number": order_id,
        "new_order_reference_number": new_order_id,
        "side": side,
        "price": price,
        "quantity": quantity,
        "execution_price": 0,
        "match_number": 0,
        "event_flags": 0,
        "feed_sequence_number": sequence,
        "exchange_timestamp": timestamp,
        "internal_stream_session_id": SESSION_ID,
    }


def _to_model_event(item: dict[str, int]) -> NormalizedEvent:
    return NormalizedEvent(
        event_type=item["event_type"],
        order_id=item["order_reference_number"],
        new_order_id=item["new_order_reference_number"],
        side=item["side"],
        price=item["price"],
        quantity=item["quantity"],
        execution_price=item["execution_price"],
        match_number=item["match_number"],
        event_flags=item["event_flags"],
        feed_sequence_number=item["feed_sequence_number"],
        exchange_timestamp=item["exchange_timestamp"],
        session_id=item["internal_stream_session_id"],
    )


def _state_digest(snapshot: dict[str, Any]) -> str:
    encoded = json.dumps(snapshot, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def _active_orders(book: OrderBook) -> list[dict[str, int]]:
    return book.get_snapshot()["orders"]


def _build_valid_event(
    book: OrderBook, stream: SHA256CounterStream, operation: EventType,
    next_order_id: int, sequence: int, timestamp: int,
) -> tuple[dict[str, int], int]:
    orders = _active_orders(book)
    if operation is not EventType.ADD and not orders:
        operation = EventType.ADD
    if operation is EventType.ADD and len(orders) >= MAX_ACTIVE_ORDERS:
        operation = EventType.DELETE

    if operation is EventType.ADD:
        event = _event_json(
            operation, next_order_id, 0, stream.randbelow(2),
            stream.randint(PRICE_MIN, PRICE_MAX), stream.randint(1, 100),
            sequence, timestamp,
        )
        return event, next_order_id + 1

    selected = orders[stream.randbelow(len(orders))]
    order_id = selected["order_id"]
    remaining = selected["remaining_quantity"]

    if operation in (EventType.EXECUTE, EventType.EXECUTE_WITH_PRICE, EventType.CANCEL):
        quantity = stream.randint(1, remaining)
        return _event_json(operation, order_id, 0, 0, 0, quantity, sequence, timestamp), next_order_id
    if operation is EventType.DELETE:
        return _event_json(operation, order_id, 0, 0, 0, 0, sequence, timestamp), next_order_id
    if operation is EventType.REPLACE:
        event = _event_json(
            operation, order_id, next_order_id, 0,
            stream.randint(PRICE_MIN, PRICE_MAX), stream.randint(1, 100),
            sequence, timestamp,
        )
        return event, next_order_id + 1
    raise AssertionError(f"unhandled operation: {operation}")


def _build_event(
    book: OrderBook, stream: SHA256CounterStream, index: int,
    next_order_id: int, seed: int,
) -> tuple[dict[str, int], int]:
    # Round-robin operation selection guarantees all six operations are present
    # in every stream. The seeded stream controls state selection and parameters.
    operation = list(EventType)[(index + seed) % len(EventType)]
    sequence = index + 1
    timestamp = 1_000_000 + index * 1_000
    valid_event, next_order_id = _build_valid_event(
        book, stream, operation, next_order_id, sequence, timestamp
    )

    # Approximately one in eleven eligible events is made semantically invalid.
    # The mutation preserves field-level validity while testing rejection atomicity.
    orders = _active_orders(book)
    if orders and stream.randbelow(11) == 0:
        event_type = EventType(valid_event["event_type"])
        if event_type is EventType.ADD:
            valid_event["order_reference_number"] = orders[0]["order_id"]
        else:
            valid_event["order_reference_number"] = (1 << 64) - 1
    return valid_event, next_order_id


def build_vector(seed: int, event_count: int) -> dict[str, Any]:
    stream = SHA256CounterStream(seed)
    book = OrderBook(max_orders=128, max_price_levels=128, expected_session_id=SESSION_ID)
    events: list[dict[str, Any]] = []
    checkpoints: list[dict[str, Any]] = []
    operation_counts = {str(int(item)): 0 for item in EventType}
    result_counts = {"APPLIED": 0, "REJECTED": 0}
    next_order_id = (seed << 16) + 1
    checkpoint_indices = {
        max(1, (event_count * quarter + 3) // 4) for quarter in range(1, 5)
    }

    for index in range(event_count):
        item, next_order_id = _build_event(book, stream, index, next_order_id, seed)
        result = book.apply_event(_to_model_event(item))
        invariant_errors = book.check_invariants()
        if invariant_errors:
            raise RuntimeError(
                f"seed {seed}, event {index + 1}: invalid book: {invariant_errors}"
            )
        if result.status not in (EventStatus.APPLIED, EventStatus.REJECTED):
            raise RuntimeError(
                f"seed {seed}, event {index + 1}: unexpected result status {result.status}"
            )
        status = result.status.value
        error = result.error_code.value if result.error_code else None
        operation_counts[str(item["event_type"])] += 1
        result_counts[status] += 1
        snapshot = book.get_snapshot()
        events.append({
            "event_index": index + 1,
            "event": item,
            "expected_status": status,
            "expected_error": error,
            "state_sha256": _state_digest(snapshot),
        })
        if index + 1 in checkpoint_indices:
            checkpoints.append({"event_index": index + 1, "state": snapshot})

    return {
        "vector_id": f"RND-{event_count:05d}-SEED-{seed}",
        "seed": seed,
        "event_count": event_count,
        "events": events,
        "operation_counts": operation_counts,
        "result_counts": result_counts,
        "checkpoints": checkpoints,
    }


def render_corpus() -> bytes:
    verify_known_answers()
    vectors = [build_vector(seed, count) for seed, count in SEED_LENGTHS]
    document = {
        "corpus": {
            "id": "M03-RANDOMIZED-ORDER-BOOK-V1",
            "version": "1.0.0",
            "algorithm": ALGORITHM_ID,
            "algorithm_version": ALGORITHM_VERSION,
            "description": "Frozen deterministic, state-aware randomized order-book event streams with per-event state digests and complete quarter-stream snapshots.",
            "max_active_orders": MAX_ACTIVE_ORDERS,
            "session_id": SESSION_ID,
            "vectors": vectors,
        }
    }
    return (json.dumps(document, indent=2, sort_keys=True) + "\n").encode("utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--check", action="store_true", help="regenerate in memory and compare byte-for-byte")
    action.add_argument("--write", action="store_true", help="write a newly generated corpus")
    args = parser.parse_args()
    generated = render_corpus()
    if args.write:
        CORPUS_PATH.parent.mkdir(parents=True, exist_ok=True)
        CORPUS_PATH.write_bytes(generated)
        print(f"Wrote {CORPUS_PATH.relative_to(REPO_ROOT)} ({len(generated)} bytes)")
        return 0
    if not CORPUS_PATH.is_file():
        print(f"Missing corpus: {CORPUS_PATH.relative_to(REPO_ROOT)}", file=sys.stderr)
        return 1
    committed = CORPUS_PATH.read_bytes()
    if committed != generated:
        print("Randomized replay corpus differs from deterministic regeneration.", file=sys.stderr)
        print("Review algorithm/model changes before using --write.", file=sys.stderr)
        return 1
    print(f"Deterministic randomized corpus check: PASS ({len(generated)} bytes)")
    print(f"Events: {sum(count for _, count in SEED_LENGTHS)}; vectors: {len(SEED_LENGTHS)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
