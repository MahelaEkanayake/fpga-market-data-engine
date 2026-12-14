#!/usr/bin/env python3
"""Replay and verify the frozen M0.3.4 randomized order-book corpus."""
from __future__ import annotations

import hashlib
import json
import os
import platform
import subprocess
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[3]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

try:
    from jsonschema import Draft202012Validator
except ImportError as exc:  # pragma: no cover
    raise SystemExit("Missing dependency 'jsonschema'. Install requirements-dev.txt first.") from exc

from software.reference_engine import EventStatus, NormalizedEvent, OrderBook
from verification.python.randomized_replay.random_stream import (
    ALGORITHM_ID, ALGORITHM_VERSION, SHA256CounterStream, verify_known_answers,
)
from verification.python.randomized_replay.generate_randomized_replay import render_corpus

CORPUS_PATH = REPO_ROOT / "verification/vectors/reference_model_vectors/randomized_order_book_v1.json"
CORPUS_SCHEMA_PATH = REPO_ROOT / "verification/schemas/randomized_order_book_v1.schema.json"
NORMALIZED_SCHEMA_PATH = REPO_ROOT / "verification/schemas/normalized_event_v1.schema.json"
EVIDENCE_PATH = REPO_ROOT / "verification/reports/evidence/randomized_replay.log"
SOURCE_PATHS = [
    REPO_ROOT / "software/reference_engine/__init__.py",
    REPO_ROOT / "software/reference_engine/events.py",
    REPO_ROOT / "software/reference_engine/model.py",
    REPO_ROOT / "software/reference_engine/invariants.py",
    REPO_ROOT / "verification/python/randomized_replay/__init__.py",
    REPO_ROOT / "verification/python/randomized_replay/random_stream.py",
    REPO_ROOT / "verification/python/randomized_replay/generate_randomized_replay.py",
    REPO_ROOT / "verification/python/randomized_replay/run_randomized_replay.py",
    CORPUS_SCHEMA_PATH,
    NORMALIZED_SCHEMA_PATH,
]
EXPECTED_SEED_LENGTHS = ((20261214, 100), (20261215, 1000), (20261216, 10000))
EXPECTED_TOTAL_EVENTS = 11100
EXPECTED_CHECKPOINTS = 12


class ReplayError(RuntimeError):
    """Raised when frozen randomized replay evidence is inconsistent."""


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def state_digest(snapshot: dict[str, Any]) -> str:
    payload = json.dumps(snapshot, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def git_provenance() -> tuple[str, str]:
    """Return the parent regression's pre-run provenance, or capture locally.

    The unified runner rewrites suite evidence before launching child runners.
    It passes its original Git snapshot through environment variables so this
    child does not mistake those expected evidence updates for source changes.
    """
    inherited_head = os.environ.get("M0_REGRESSION_GIT_HEAD")
    inherited_tree = os.environ.get("M0_REGRESSION_WORKTREE")
    if inherited_head and inherited_tree:
        return inherited_head, inherited_tree
    try:
        head = subprocess.run(
            ["git", "rev-parse", "HEAD"], cwd=REPO_ROOT,
            text=True, capture_output=True, check=False,
        )
        status = subprocess.run(
            ["git", "status", "--porcelain=v1", "--untracked-files=all"],
            cwd=REPO_ROOT, text=True, capture_output=True, check=False,
        )
        if head.returncode != 0 or status.returncode != 0:
            return "unavailable", "unavailable"
        return head.stdout.strip(), ("clean" if not status.stdout.strip() else "dirty")
    except OSError:
        return "unavailable", "unavailable"


def source_digest() -> str:
    digest = hashlib.sha256()
    for path in [*SOURCE_PATHS, CORPUS_PATH]:
        relative = path.relative_to(REPO_ROOT).as_posix()
        digest.update(relative.encode("utf-8") + b"\0")
        digest.update(path.read_bytes() + b"\0")
    return digest.hexdigest()


def to_model_event(item: dict[str, int]) -> NormalizedEvent:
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


def _validate_snapshot(snapshot: dict[str, Any], where: str) -> None:
    orders = snapshot.get("orders")
    if not isinstance(orders, list):
        raise ReplayError(f"{where}: snapshot orders must be a list")
    order_by_id: dict[int, dict[str, Any]] = {}
    for order in orders:
        order_id = order.get("order_id")
        if order_id in order_by_id:
            raise ReplayError(f"{where}: duplicate order ID {order_id}")
        order_by_id[order_id] = order

    membership: list[int] = []
    price_keys: list[tuple[int, int]] = []
    for side, key, descending in ((0, "buy_levels", True), (1, "sell_levels", False)):
        levels = snapshot.get(key)
        if not isinstance(levels, list):
            raise ReplayError(f"{where}: {key} must be a list")
        prices = [level.get("price") for level in levels]
        if prices != sorted(prices, reverse=descending):
            raise ReplayError(f"{where}: {key} price ordering is invalid")
        for level in levels:
            price = level.get("price")
            ids = level.get("order_ids")
            if level.get("side") != side or not isinstance(ids, list):
                raise ReplayError(f"{where}: malformed {key} level")
            if level.get("order_count") != len(ids):
                raise ReplayError(f"{where}: level count mismatch at {side}/{price}")
            aggregate = 0
            for order_id in ids:
                order = order_by_id.get(order_id)
                if order is None:
                    raise ReplayError(f"{where}: level references missing order {order_id}")
                if order.get("side") != side or order.get("price") != price:
                    raise ReplayError(f"{where}: order {order_id} has incorrect level membership")
                aggregate += order.get("remaining_quantity", 0)
                membership.append(order_id)
            if aggregate != level.get("aggregate_quantity"):
                raise ReplayError(f"{where}: aggregate mismatch at {side}/{price}")
            price_keys.append((side, price))

    if len(membership) != len(set(membership)) or set(membership) != set(order_by_id):
        raise ReplayError(f"{where}: order table and FIFO membership differ")
    if snapshot.get("active_order_count") != len(orders):
        raise ReplayError(f"{where}: active order count mismatch")
    if snapshot.get("active_price_level_count") != len(price_keys):
        raise ReplayError(f"{where}: active price-level count mismatch")
    bids = [price for side, price in price_keys if side == 0]
    asks = [price for side, price in price_keys if side == 1]
    if snapshot.get("best_bid") != (max(bids) if bids else None):
        raise ReplayError(f"{where}: best bid mismatch")
    if snapshot.get("best_ask") != (min(asks) if asks else None):
        raise ReplayError(f"{where}: best ask mismatch")
    spread = None if not bids or not asks else min(asks) - max(bids)
    if snapshot.get("spread") != spread:
        raise ReplayError(f"{where}: spread mismatch")
    if snapshot.get("book_valid") is not True:
        raise ReplayError(f"{where}: randomized corpus must not invalidate the book")


def main() -> int:
    git_head, tree_state = git_provenance()
    if not CORPUS_PATH.is_file():
        raise ReplayError(f"Missing randomized replay corpus: {CORPUS_PATH}")
    document = json.loads(CORPUS_PATH.read_text(encoding="utf-8"))
    corpus_schema = json.loads(CORPUS_SCHEMA_PATH.read_text(encoding="utf-8"))
    normalized_schema = json.loads(NORMALIZED_SCHEMA_PATH.read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(corpus_schema)
    Draft202012Validator.check_schema(normalized_schema)
    errors = sorted(Draft202012Validator(corpus_schema).iter_errors(document), key=lambda e: list(map(str, e.absolute_path)))
    if errors:
        first = errors[0]
        raise ReplayError(f"Corpus schema error at {list(first.absolute_path)}: {first.message}")
    normalized_validator = Draft202012Validator(normalized_schema)

    verify_known_answers()
    # Prove the checked-in event inputs and expected results are exactly the
    # deterministic output of the versioned generator. Ordinary regression
    # never writes the corpus.
    if render_corpus() != CORPUS_PATH.read_bytes():
        raise ReplayError("Frozen randomized corpus differs from byte-identical deterministic regeneration")
    for invalid_seed in (-1, 1 << 64, True, "1"):
        try:
            SHA256CounterStream(invalid_seed)  # type: ignore[arg-type]
        except ValueError:
            pass
        else:
            raise ReplayError(f"Random stream accepted invalid seed {invalid_seed!r}")
    for invalid_bound in (0, -1, (1 << 64) + 1, True, 1.5):
        try:
            SHA256CounterStream(1).randbelow(invalid_bound)  # type: ignore[arg-type]
        except ValueError:
            pass
        else:
            raise ReplayError(f"Random stream accepted invalid bound {invalid_bound!r}")
    corpus = document["corpus"]
    if corpus["algorithm"] != ALGORITHM_ID or corpus["algorithm_version"] != ALGORITHM_VERSION:
        raise ReplayError("Corpus random algorithm identifier/version does not match the implementation")
    vectors = corpus["vectors"]
    actual_seed_lengths = tuple((vector["seed"], vector["event_count"]) for vector in vectors)
    if actual_seed_lengths != EXPECTED_SEED_LENGTHS:
        raise ReplayError(f"Unexpected vector seed/length inventory: {actual_seed_lengths}")

    totals = Counter()
    operation_totals = Counter()
    vector_summaries: list[str] = []
    checkpoint_total = 0

    for vector in vectors:
        vector_id = vector["vector_id"]
        seed = vector["seed"]
        event_count = vector["event_count"]
        if len(vector["events"]) != event_count:
            raise ReplayError(f"{vector_id}: event_count does not match events array length")
        expected_checkpoints = {(event_count * quarter + 3) // 4 for quarter in range(1, 5)}
        actual_checkpoints = {item["event_index"] for item in vector["checkpoints"]}
        if actual_checkpoints != expected_checkpoints or len(actual_checkpoints) != 4:
            raise ReplayError(f"{vector_id}: checkpoint indices are not the four quarter-stream positions")
        checkpoint_by_index = {item["event_index"]: item["state"] for item in vector["checkpoints"]}

        book = OrderBook(max_orders=128, max_price_levels=128, expected_session_id=corpus["session_id"])
        vector_results = Counter()
        vector_operations = Counter()
        previous_sequence = 0
        for expected_index, entry in enumerate(vector["events"], start=1):
            where = f"{vector_id} event {expected_index}"
            if entry["event_index"] != expected_index:
                raise ReplayError(f"{where}: event index is not contiguous")
            event_document = entry["event"]
            validation_errors = list(normalized_validator.iter_errors(event_document))
            if validation_errors:
                error = validation_errors[0]
                raise ReplayError(f"{where}: normalized-event schema error at {list(error.absolute_path)}: {error.message}")
            sequence = event_document["feed_sequence_number"]
            if sequence <= previous_sequence:
                raise ReplayError(f"{where}: feed sequence is not strictly increasing")
            previous_sequence = sequence
            operation = str(event_document["event_type"])
            vector_operations[operation] += 1
            operation_totals[operation] += 1

            before = book.get_snapshot()
            result = book.apply_event(to_model_event(event_document))
            invariant_errors = book.check_invariants()
            if invariant_errors:
                raise ReplayError(f"{where}: invariant failures: {invariant_errors}")
            if book.active_order_count > corpus["max_active_orders"]:
                raise ReplayError(f"{where}: generator exceeded max_active_orders")
            if result.status not in (EventStatus.APPLIED, EventStatus.REJECTED):
                raise ReplayError(f"{where}: unexpected status {result.status.value}")
            status = result.status.value
            error_code = result.error_code.value if result.error_code else None
            if status != entry["expected_status"]:
                raise ReplayError(f"{where}: status mismatch expected={entry['expected_status']} actual={status}")
            if error_code != entry["expected_error"]:
                raise ReplayError(f"{where}: error mismatch expected={entry['expected_error']} actual={error_code}")
            after = book.get_snapshot()
            if status == "REJECTED" and before != after:
                raise ReplayError(f"{where}: rejected event changed complete book snapshot")
            actual_digest = state_digest(after)
            if actual_digest != entry["state_sha256"]:
                raise ReplayError(f"{where}: state digest mismatch expected={entry['state_sha256']} actual={actual_digest}")
            if expected_index in checkpoint_by_index:
                expected_state = checkpoint_by_index[expected_index]
                _validate_snapshot(expected_state, f"{vector_id} checkpoint {expected_index}")
                if after != expected_state:
                    raise ReplayError(f"{where}: complete snapshot differs from checkpoint")
                checkpoint_total += 1

            vector_results[status] += 1
            totals[status] += 1

        if any(vector_operations[str(code)] == 0 for code in range(1, 7)):
            raise ReplayError(f"{vector_id}: one or more supported operations are absent")
        if sum(vector_operations.values()) != event_count:
            raise ReplayError(f"{vector_id}: operation count total mismatch")
        if dict(vector_operations) != vector["operation_counts"]:
            raise ReplayError(f"{vector_id}: stored operation_counts mismatch")
        if dict(vector_results) != vector["result_counts"]:
            raise ReplayError(f"{vector_id}: stored result_counts mismatch")
        totals["events"] += event_count
        vector_summaries.append(
            f"{vector_id}: seed={seed}, events={event_count}, "
            f"APPLIED={vector_results['APPLIED']}, REJECTED={vector_results['REJECTED']}, "
            f"checkpoints={len(vector['checkpoints'])}"
        )

    if totals["events"] != EXPECTED_TOTAL_EVENTS or checkpoint_total != EXPECTED_CHECKPOINTS:
        raise ReplayError(
            f"Corpus totals mismatch: events={totals['events']}, checkpoints={checkpoint_total}"
        )
    if sum(operation_totals.values()) != EXPECTED_TOTAL_EVENTS:
        raise ReplayError("Aggregate operation count does not equal the event total")

    lines = [
        "M0.3.4 DETERMINISTIC RANDOMIZED ORDER-BOOK REPLAY",
        f"Timestamp UTC: {datetime.now(timezone.utc).replace(microsecond=0).isoformat()}",
        f"Python: {platform.python_version()}",
        f"Git HEAD at regression/replay start: {git_head}",
        f"Working tree at regression/replay start: {tree_state}",
        f"Algorithm: {ALGORITHM_ID} v{ALGORITHM_VERSION}",
        "Known-answer checks: 4/4 PASS",
        "Generator byte-identical check: PASS",
        "Random-stream argument validation: PASS",
        f"Corpus SHA-256: {sha256_file(CORPUS_PATH)}",
        f"Corpus/schema/model/runner source SHA-256: {source_digest()}",
        f"Vectors: {len(vectors)}",
        f"Events replayed: {totals['events']}",
        f"Complete snapshots compared: {checkpoint_total}",
        f"APPLIED: {totals['APPLIED']}",
        f"REJECTED: {totals['REJECTED']}",
        "Operation counts: " + json.dumps(dict(sorted(operation_totals.items())), sort_keys=True),
        "", *vector_summaries, "", "Deterministic randomized replay: PASS",
    ]
    report = "\n".join(lines) + "\n"
    EVIDENCE_PATH.parent.mkdir(parents=True, exist_ok=True)
    EVIDENCE_PATH.write_text(report, encoding="utf-8")
    print(report, end="")
    print(f"Evidence: {EVIDENCE_PATH.relative_to(REPO_ROOT)}")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, ValueError, KeyError, TypeError, json.JSONDecodeError, ReplayError, AssertionError) as exc:
        print(f"RND FAIL: {exc}", file=sys.stderr)
        raise SystemExit(1)
