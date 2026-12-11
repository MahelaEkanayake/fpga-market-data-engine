#!/usr/bin/env python3
"""Shared helpers for PROT-001 through PROT-008."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[3]
PYTHON_MODULE_DIR = REPO_ROOT / "software" / "python"
sys.path.insert(0, str(PYTHON_MODULE_DIR))

FIELD_LAYOUT = (
    ("event_type", 8),
    ("order_reference_number", 64),
    ("new_order_reference_number", 64),
    ("side", 1),
    ("price", 32),
    ("quantity", 32),
    ("execution_price", 32),
    ("match_number", 64),
    ("event_flags", 8),
    ("feed_sequence_number", 64),
    ("exchange_timestamp", 64),
    ("internal_stream_session_id", 32),
)
PAYLOAD_WIDTH = 465
SERIALIZED_LENGTH = 59
SLOT_LENGTH = 64

class TestFailure(AssertionError):
    pass

def require(condition: bool, message: str) -> None:
    if not condition:
        raise TestFailure(message)

def load_json(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as f:
        obj = json.load(f)
    require(isinstance(obj, dict), f"{path.name}: JSON root must be an object")
    return obj

def vector_dir(test_id: str) -> Path:
    number = test_id.lower().replace("-", "")
    return REPO_ROOT / "verification" / "vectors" / "protocol_test_vectors" / number

def load_vectors(test_id: str) -> list[tuple[Path, dict[str, Any]]]:
    directory = vector_dir(test_id)
    files = sorted(directory.glob("*.json"))
    require(directory.is_dir(), f"Missing vector directory: {directory}")
    require(bool(files), f"No JSON vectors found in {directory}")
    return [(path, load_json(path)) for path in files]

def reference_payload(event: dict[str, Any]) -> int:
    """Independent field concatenation reference derived from the protocol table."""
    payload = 0
    for name, width in FIELD_LAYOUT:
        if name not in event:
            raise TestFailure(f"Input missing field: {name}")
        value = event[name]
        if type(value) is not int or value < 0 or value >= (1 << width):
            raise TestFailure(f"{name} must be an unsigned {width}-bit integer")
        payload = (payload << width) | value
    return payload

def reference_serialize(event: dict[str, Any]) -> bytes:
    payload = reference_payload(event)
    return (payload << 7).to_bytes(SERIALIZED_LENGTH, "big")

def event_contract_errors(event: dict[str, Any]) -> list[str]:
    """Check project event field-validity and flag rules from protocol v1.0."""
    errors: list[str] = []
    try:
        reference_payload(event)
    except TestFailure as exc:
        return [str(exc)]

    # The ITCH timestamp is 48 bits and is zero-extended into the 64-bit field.
    if event["exchange_timestamp"] >= (1 << 48):
        errors.append("exchange_timestamp exceeds the 48-bit source timestamp")

    if event["event_flags"] & 0xFC:
        errors.append("reserved event flag bits [7:2] must be zero")

    code = event["event_type"]
    order_id = event["order_reference_number"]
    new_id = event["new_order_reference_number"]
    side = event["side"]
    price = event["price"]
    qty = event["quantity"]
    exec_price = event["execution_price"]
    match_no = event["match_number"]
    flags = event["event_flags"]

    def expect_zero(field: str, value: int) -> None:
        if value != 0:
            errors.append(f"{field} must be zero for event type 0x{code:02X}")

    if code == 1:  # ADD
        if order_id == 0: errors.append("ADD order_reference_number must be non-zero")
        if side not in (0, 1): errors.append("ADD side must be 0 (BUY) or 1 (SELL)")
        if price == 0: errors.append("ADD price must be non-zero")
        if qty == 0: errors.append("ADD quantity must be non-zero")
        for n, v in (("new_order_reference_number", new_id), ("execution_price", exec_price),
                     ("match_number", match_no), ("event_flags", flags)):
            expect_zero(n, v)
    elif code == 2:  # EXECUTE
        if order_id == 0: errors.append("EXECUTE order_reference_number must be non-zero")
        if qty == 0: errors.append("EXECUTE quantity must be non-zero")
        if match_no == 0: errors.append("EXECUTE match_number must be non-zero")
        for n, v in (("new_order_reference_number", new_id), ("side", side), ("price", price),
                     ("execution_price", exec_price)):
            expect_zero(n, v)
        if flags != 0x02: errors.append("EXECUTE event_flags must be 0x02")
    elif code == 3:  # EXECUTE_WITH_PRICE
        if order_id == 0: errors.append("EXECUTE_WITH_PRICE order_reference_number must be non-zero")
        if qty == 0: errors.append("EXECUTE_WITH_PRICE quantity must be non-zero")
        if exec_price == 0: errors.append("EXECUTE_WITH_PRICE execution_price must be non-zero")
        if match_no == 0: errors.append("EXECUTE_WITH_PRICE match_number must be non-zero")
        for n, v in (("new_order_reference_number", new_id), ("side", side), ("price", price)):
            expect_zero(n, v)
        if flags not in (0x00, 0x03):
            errors.append("EXECUTE_WITH_PRICE flags must be 0x03 for printable Y or 0x00 for N")
    elif code == 4:  # CANCEL
        if order_id == 0: errors.append("CANCEL order_reference_number must be non-zero")
        if qty == 0: errors.append("CANCEL quantity must be non-zero")
        for n, v in (("new_order_reference_number", new_id), ("side", side), ("price", price),
                     ("execution_price", exec_price), ("match_number", match_no),
                     ("event_flags", flags)):
            expect_zero(n, v)
    elif code == 5:  # DELETE
        if order_id == 0: errors.append("DELETE order_reference_number must be non-zero")
        for n, v in (("new_order_reference_number", new_id), ("side", side), ("price", price),
                     ("quantity", qty), ("execution_price", exec_price), ("match_number", match_no),
                     ("event_flags", flags)):
            expect_zero(n, v)
    elif code == 6:  # REPLACE
        if order_id == 0: errors.append("REPLACE old order_reference_number must be non-zero")
        if new_id == 0: errors.append("REPLACE new_order_reference_number must be non-zero")
        if price == 0: errors.append("REPLACE price must be non-zero")
        if qty == 0: errors.append("REPLACE quantity must be non-zero")
        for n, v in (("side", side), ("execution_price", exec_price), ("match_number", match_no),
                     ("event_flags", flags)):
            expect_zero(n, v)
    elif code in (7, 8):  # TRADE / TRADE_REVERSAL
        if qty == 0: errors.append("TRADE quantity must be non-zero")
        if exec_price == 0: errors.append("TRADE execution_price must be non-zero")
        if match_no == 0: errors.append("TRADE match_number must be non-zero")
        for n, v in (("order_reference_number", order_id), ("new_order_reference_number", new_id),
                     ("side", side), ("price", price)):
            expect_zero(n, v)
        if flags != 0x02:
            errors.append("TRADE / TRADE_REVERSAL event_flags must be 0x02")
    else:
        errors.append(f"unknown normalized event_type 0x{code:02X}")

    return errors

def serialize_with_project(event: dict[str, Any]) -> bytes:
    """Call the repository serializer; adapt the integer packer if needed."""
    try:
        import event_serializer
    except ImportError as exc:
        raise TestFailure(
            "Cannot import software/python/event_serializer.py. "
            f"Expected module at {PYTHON_MODULE_DIR}. Import error: {exc}"
        ) from exc

    if hasattr(event_serializer, "serialize_event"):
        actual = event_serializer.serialize_event(event)
        if not isinstance(actual, (bytes, bytearray)):
            raise TestFailure(
                "serialize_event must return bytes/bytearray; "
                f"got {type(actual).__name__}"
            )
        return bytes(actual)

    if hasattr(event_serializer, "pack_event_payload"):
        packed = event_serializer.pack_event_payload(event)
        if type(packed) is int:
            if packed < 0 or packed >= (1 << PAYLOAD_WIDTH):
                raise TestFailure("pack_event_payload returned an out-of-range integer")
            return (packed << 7).to_bytes(SERIALIZED_LENGTH, "big")
        if isinstance(packed, (bytes, bytearray)):
            packed = bytes(packed)
            if len(packed) == SERIALIZED_LENGTH:
                return packed
        raise TestFailure(
            "pack_event_payload must return a 465-bit integer or a 59-byte image; "
            f"got {type(packed).__name__}"
        )

    raise TestFailure(
        "event_serializer.py must export serialize_event(event) or "
        "pack_event_payload(event)"
    )

def check_canonical_image(image: bytes) -> None:
    require(len(image) == SERIALIZED_LENGTH, f"canonical image must be {SERIALIZED_LENGTH} bytes")
    require((image[-1] & 0x7F) == 0, "the seven low padding bits in byte 58 must be zero")

def make_axi_beats(image: bytes) -> list[dict[str, Any]]:
    check_canonical_image(image)
    return [
        {"byte_lane_order": image[:32], "tkeep": 0xFFFFFFFF, "tlast": 0},
        {"byte_lane_order": image[32:] + bytes(5), "tkeep": 0x07FFFFFF, "tlast": 1},
    ]

def make_slot(image: bytes) -> bytes:
    check_canonical_image(image)
    return image + bytes(5)

def check_staging_slot(slot: bytes) -> None:
    require(len(slot) == SLOT_LENGTH, f"staging slot must be {SLOT_LENGTH} bytes")
    require(slot[59:] == bytes(5), "five staging-slot padding bytes must be zero")

def make_event_beats(event: dict[str, Any]) -> list[dict[str, Any]]:
    return make_axi_beats(serialize_with_project(event))

def format_pass(test_id: str, message: str) -> int:
    print(f"{test_id}: PASS — {message}")
    return 0

def main_guard(test_id: str, callback) -> int:
    try:
        message = callback()
        return format_pass(test_id, message)
    except (OSError, ValueError, KeyError, TypeError, TestFailure) as exc:
        print(f"{test_id}: FAIL — {exc}")
        return 1
