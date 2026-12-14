#!/usr/bin/env python3
"""Replay versioned semantic order-book vectors against the Python reference model.

The checked-in JSON file contains fixed expected results and complete book
snapshots after every event. This runner never regenerates those expectations.
"""
from __future__ import annotations

import copy
import hashlib
import json
import platform
import subprocess
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[3]
PYTHON_DIR = REPO_ROOT / "verification" / "python"
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

try:
    from jsonschema import Draft202012Validator
except ImportError as exc:  # pragma: no cover - exercised on missing dependency
    raise SystemExit(
        "Missing dependency 'jsonschema'. Install requirements-dev.txt first."
    ) from exc

from software.reference_engine import NormalizedEvent, OrderBook

VECTOR_PATH = REPO_ROOT / "verification" / "vectors" / "reference_model_vectors" / "semantic_order_book_v1.json"
VECTOR_SCHEMA_PATH = REPO_ROOT / "verification" / "schemas" / "semantic_order_book_v1.schema.json"
NORMALIZED_SCHEMA_PATH = REPO_ROOT / "verification" / "schemas" / "normalized_event_v1.schema.json"
EVIDENCE_PATH = REPO_ROOT / "verification" / "reports" / "evidence" / "semantic_vectors.log"
MODEL_PATHS = [
    REPO_ROOT / "software" / "reference_engine" / "__init__.py",
    REPO_ROOT / "software" / "reference_engine" / "events.py",
    REPO_ROOT / "software" / "reference_engine" / "model.py",
    REPO_ROOT / "software" / "reference_engine" / "invariants.py",
]
RUNNER_PATH = Path(__file__).resolve()
EXPECTED_VECTOR_STEPS = {
    "SEM-001-TWO-SIDED-LIFECYCLE": 8,
    "SEM-002-PRICE-SORTING-AND-PROMOTION": 9,
    "SEM-003-REPLACE-LOSES-FIFO-PRIORITY": 7,
    "SEM-004-REJECTION-ATOMICITY": 6,
}
EXPECTED_EVENT_COUNT = 30
EXPECTED_OPERATION_COUNTS = {1: 13, 2: 3, 3: 1, 4: 4, 5: 6, 6: 3}
EXPECTED_RESULT_COUNTS = {"APPLIED": 26, "REJECTED": 4}
EXPECTED_REJECTION_ERRORS = {
    "UNKNOWN_ORDER_ID": 2,
    "QUANTITY_EXCEEDS_REMAINING": 1,
    "DUPLICATE_ORDER_ID": 1,
}


class SemanticVectorError(RuntimeError):
    """Raised when a vector definition or expected checkpoint is inconsistent."""


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    digest.update(path.read_bytes())
    return digest.hexdigest()


def source_digest() -> str:
    digest = hashlib.sha256()
    for path in [VECTOR_PATH, VECTOR_SCHEMA_PATH, NORMALIZED_SCHEMA_PATH, *MODEL_PATHS, RUNNER_PATH]:
        relative = path.relative_to(REPO_ROOT).as_posix()
        digest.update(relative.encode("utf-8") + b"\0")
        digest.update(path.read_bytes() + b"\0")
    return digest.hexdigest()


def git_head() -> str:
    try:
        result = subprocess.run(
            ["git", "rev-parse", "HEAD"], cwd=REPO_ROOT,
            text=True, capture_output=True, check=False,
        )
        return result.stdout.strip() if result.returncode == 0 else "unavailable"
    except OSError:
        return "unavailable"


def format_schema_errors(validator: Draft202012Validator, instance: Any) -> list[str]:
    errors = sorted(validator.iter_errors(instance), key=lambda e: list(map(str, e.absolute_path)))
    return [
        f"{'/'.join(map(str, error.absolute_path)) or '<root>'}: {error.message}"
        for error in errors
    ]


def validate_snapshot_consistency(snapshot: dict[str, Any], vector_id: str, step: int) -> None:
    """Check the checkpoint's internal arithmetic and membership independently."""
    where = f"{vector_id} step {step}"
    orders = snapshot["orders"]
    order_by_id: dict[int, dict[str, Any]] = {}
    for order in orders:
        order_id = order["order_id"]
        if order_id in order_by_id:
            raise SemanticVectorError(f"{where}: duplicate order {order_id} in snapshot order table")
        order_by_id[order_id] = order

    all_members: list[int] = []
    all_prices: list[tuple[int, int]] = []
    for expected_side, key in ((0, "buy_levels"), (1, "sell_levels")):
        levels = snapshot[key]
        prices = [level["price"] for level in levels]
        expected_prices = sorted(prices, reverse=(expected_side == 0))
        if prices != expected_prices:
            raise SemanticVectorError(f"{where}: {key} is not in the required price order")
        for level in levels:
            if level["side"] != expected_side:
                raise SemanticVectorError(f"{where}: side mismatch in {key}")
            if level["order_count"] != len(level["order_ids"]):
                raise SemanticVectorError(f"{where}: order_count mismatch at {key} price {level['price']}")
            quantity = 0
            for order_id in level["order_ids"]:
                order = order_by_id.get(order_id)
                if order is None:
                    raise SemanticVectorError(f"{where}: level references missing order {order_id}")
                if order["side"] != expected_side or order["price"] != level["price"]:
                    raise SemanticVectorError(f"{where}: order {order_id} does not match its level")
                quantity += order["remaining_quantity"]
                all_members.append(order_id)
            if quantity != level["aggregate_quantity"]:
                raise SemanticVectorError(f"{where}: aggregate quantity mismatch at {key} price {level['price']}")
            all_prices.append((expected_side, level["price"]))

    if len(all_members) != len(set(all_members)):
        raise SemanticVectorError(f"{where}: order appears in multiple price-level queues")
    if set(all_members) != set(order_by_id):
        raise SemanticVectorError(f"{where}: order table and level membership differ")
    if snapshot["active_order_count"] != len(orders):
        raise SemanticVectorError(f"{where}: active_order_count mismatch")
    if snapshot["active_price_level_count"] != len(all_prices):
        raise SemanticVectorError(f"{where}: active_price_level_count mismatch")

    bids = [price for side, price in all_prices if side == 0]
    asks = [price for side, price in all_prices if side == 1]
    best_bid = max(bids) if bids else None
    best_ask = min(asks) if asks else None
    spread = None if best_bid is None or best_ask is None else best_ask - best_bid
    if snapshot["best_bid"] != best_bid:
        raise SemanticVectorError(f"{where}: best_bid is inconsistent with BUY levels")
    if snapshot["best_ask"] != best_ask:
        raise SemanticVectorError(f"{where}: best_ask is inconsistent with SELL levels")
    if snapshot["spread"] != spread:
        raise SemanticVectorError(f"{where}: spread is inconsistent with best prices")


def normalized_event(raw: dict[str, Any]) -> NormalizedEvent:
    return NormalizedEvent(
        event_type=raw["event_type"],
        order_id=raw["order_reference_number"],
        new_order_id=raw["new_order_reference_number"],
        side=raw["side"],
        price=raw["price"],
        quantity=raw["quantity"],
        execution_price=raw["execution_price"],
        match_number=raw["match_number"],
        event_flags=raw["event_flags"],
        feed_sequence_number=raw["feed_sequence_number"],
        exchange_timestamp=raw["exchange_timestamp"],
        session_id=raw["internal_stream_session_id"],
    )


def main() -> int:
    for path in (VECTOR_PATH, VECTOR_SCHEMA_PATH, NORMALIZED_SCHEMA_PATH, *MODEL_PATHS):
        if not path.is_file():
            raise SystemExit(f"Required semantic-vector input is missing: {path.relative_to(REPO_ROOT)}")

    vector_schema = json.loads(VECTOR_SCHEMA_PATH.read_text(encoding="utf-8"))
    normalized_schema = json.loads(NORMALIZED_SCHEMA_PATH.read_text(encoding="utf-8"))
    document = json.loads(VECTOR_PATH.read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(vector_schema)
    Draft202012Validator.check_schema(normalized_schema)
    vector_validator = Draft202012Validator(vector_schema)
    normalized_validator = Draft202012Validator(normalized_schema)

    document_errors = format_schema_errors(vector_validator, document)
    if document_errors:
        raise SemanticVectorError("Semantic vector document schema failure:\n- " + "\n- ".join(document_errors))

    vectors = document["vectors"]
    vector_ids = [vector["vector_id"] for vector in vectors]
    if len(vector_ids) != len(set(vector_ids)):
        raise SemanticVectorError("Vector IDs must be unique")
    actual_inventory = {vector["vector_id"]: len(vector["events"]) for vector in vectors}
    if actual_inventory != EXPECTED_VECTOR_STEPS:
        raise SemanticVectorError(
            "Semantic vector inventory mismatch: "
            f"expected={EXPECTED_VECTOR_STEPS}, actual={actual_inventory}"
        )

    totals: Counter[str] = Counter()
    rejection_errors: Counter[str] = Counter()
    operation_counts: Counter[int] = Counter()
    vector_summary: list[str] = []

    for vector in vectors:
        vector_id = vector["vector_id"]
        config = vector["book_config"]
        book = OrderBook(
            max_orders=config["max_orders"],
            max_price_levels=config["max_price_levels"],
            expected_session_id=config["expected_session_id"],
        )
        last_sequence = -1
        previous_names: set[str] = set()
        vector_rejected = 0

        for expected_step, step in enumerate(vector["events"], start=1):
            if step["step"] != expected_step:
                raise SemanticVectorError(f"{vector_id}: step numbers must be contiguous from 1")
            if step["step_name"] in previous_names:
                raise SemanticVectorError(f"{vector_id}: duplicate step_name {step['step_name']!r}")
            previous_names.add(step["step_name"])

            raw_event = step["event"]
            event_errors = format_schema_errors(normalized_validator, raw_event)
            if event_errors:
                raise SemanticVectorError(
                    f"{vector_id} step {expected_step} normalized event schema failure:\n- "
                    + "\n- ".join(event_errors)
                )
            sequence = raw_event["feed_sequence_number"]
            if sequence <= last_sequence:
                raise SemanticVectorError(f"{vector_id}: feed sequence numbers must strictly increase")
            last_sequence = sequence
            operation_counts[raw_event["event_type"]] += 1

            before = copy.deepcopy(book.get_snapshot())
            result = book.apply_event(normalized_event(raw_event))
            expected_result = step["expected_result"]
            actual_result = {
                "status": result.status.value,
                "error_code": result.error_code.value if result.error_code else None,
                "event_type": result.event_type,
                "feed_sequence_number": result.feed_sequence_number,
            }
            if actual_result != expected_result:
                raise SemanticVectorError(
                    f"{vector_id} step {expected_step} ({step['step_name']}): result mismatch\n"
                    f"expected={json.dumps(expected_result, sort_keys=True)}\n"
                    f"actual={json.dumps(actual_result, sort_keys=True)}"
                )

            actual_snapshot = book.get_snapshot()
            expected_snapshot = step["expected_snapshot"]
            validate_snapshot_consistency(expected_snapshot, vector_id, expected_step)
            if actual_snapshot != expected_snapshot:
                raise SemanticVectorError(
                    f"{vector_id} step {expected_step} ({step['step_name']}): complete snapshot mismatch\n"
                    f"expected={json.dumps(expected_snapshot, sort_keys=True)}\n"
                    f"actual={json.dumps(actual_snapshot, sort_keys=True)}"
                )

            if result.status.value == "REJECTED":
                vector_rejected += 1
                rejection_errors[result.error_code.value if result.error_code else "<none>"] += 1
                totals["atomic_rejection_checks"] += 1
                if actual_snapshot != before:
                    raise SemanticVectorError(f"{vector_id} step {expected_step}: rejected event changed the book")
            if book.book_valid:
                violations = book.check_invariants()
                if violations:
                    raise SemanticVectorError(
                        f"{vector_id} step {expected_step}: model invariant failure: {violations}"
                    )

            totals["events"] += 1
            totals["checkpoints"] += 1
            totals[result.status.value.lower()] += 1

        vector_summary.append(f"{vector_id}: {len(vector['events'])} events, {vector_rejected} rejected")
        totals["vectors"] += 1

    if totals["events"] != EXPECTED_EVENT_COUNT:
        raise SemanticVectorError(
            f"Expected {EXPECTED_EVENT_COUNT} events, observed {totals['events']}"
        )
    actual_operations = dict(sorted(operation_counts.items()))
    if actual_operations != EXPECTED_OPERATION_COUNTS:
        raise SemanticVectorError(
            f"Operation coverage mismatch: expected={EXPECTED_OPERATION_COUNTS}, actual={actual_operations}"
        )
    actual_results = {name: totals[name.lower()] for name in EXPECTED_RESULT_COUNTS}
    if actual_results != EXPECTED_RESULT_COUNTS:
        raise SemanticVectorError(
            f"Result coverage mismatch: expected={EXPECTED_RESULT_COUNTS}, actual={actual_results}"
        )
    actual_rejection_errors = dict(sorted(rejection_errors.items()))
    if actual_rejection_errors != EXPECTED_REJECTION_ERRORS:
        raise SemanticVectorError(
            "Rejection-error coverage mismatch: "
            f"expected={EXPECTED_REJECTION_ERRORS}, actual={actual_rejection_errors}"
        )
    if totals["atomic_rejection_checks"] != EXPECTED_RESULT_COUNTS["REJECTED"]:
        raise SemanticVectorError("Every expected rejected event must have an atomicity check")

    run_stamp = datetime.now(timezone.utc).replace(microsecond=0).isoformat()
    evidence = [
        "M0.3 VERSIONED SEMANTIC ORDER-BOOK VECTOR REGRESSION",
        f"Timestamp UTC: {run_stamp}",
        f"Python: {platform.python_version()}",
        f"Git HEAD at test time: {git_head()}",
        f"Vector set: {document['vector_set']['id']} v{document['vector_set']['version']}",
        f"Vector corpus SHA-256: {sha256_file(VECTOR_PATH)}",
        f"Vector/schema/model/runner source SHA-256: {source_digest()}",
        f"Vectors: {totals['vectors']}",
        f"Events replayed: {totals['events']}",
        f"Complete state checkpoints compared: {totals['checkpoints']}",
        f"APPLIED: {totals['applied']}",
        f"REJECTED: {totals['rejected']}",
        f"Atomic rejection checks: {totals['atomic_rejection_checks']}",
        "Per-operation counts: " + json.dumps(actual_operations, sort_keys=True),
        "Rejection error counts: " + json.dumps(actual_rejection_errors, sort_keys=True),
        "",
        *vector_summary,
        "",
        "Semantic order-book vector regression: PASS",
    ]
    report = "\n".join(evidence) + "\n"
    EVIDENCE_PATH.parent.mkdir(parents=True, exist_ok=True)
    EVIDENCE_PATH.write_text(report, encoding="utf-8")
    print(report, end="")
    print(f"Evidence: {EVIDENCE_PATH.relative_to(REPO_ROOT)}")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, json.JSONDecodeError, SemanticVectorError, KeyError, TypeError, ValueError) as exc:
        print(f"SEMANTIC VECTOR REGRESSION: FAILED: {exc}", file=sys.stderr)
        raise SystemExit(1) from exc
