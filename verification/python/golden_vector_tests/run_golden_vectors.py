#!/usr/bin/env python3
"""Run every JSON golden vector against the Python event serializer.

Run from the repository root:
    python3 verification/python/golden_vector_tests/run_golden_vectors.py

The script also works when invoked from another working directory.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any


REPO_ROOT = Path(__file__).resolve().parents[3]
PYTHON_MODULE_DIR = REPO_ROOT / "software" / "python"
DEFAULT_VECTORS_DIR = REPO_ROOT / "verification" / "vectors" / "golden_vectors"

# Make the project serializer importable when this script is run directly.
sys.path.insert(0, str(PYTHON_MODULE_DIR))

try:
    from event_serializer import FIELD_LAYOUT, PAYLOAD_WIDTH, serialize_event
except ImportError as exc:
    raise SystemExit(
        "Could not import the project serializer. Expected to find "
        f"event_serializer.py in: {PYTHON_MODULE_DIR}\n"
        f"Import error: {exc}"
    ) from exc


CANONICAL_SERIALIZED_LENGTH = (PAYLOAD_WIDTH + 7) // 8
EXPECTED_FIELD_NAMES = {name for name, _width in FIELD_LAYOUT}


def display_path(path: Path) -> str:
    """Return repository-relative paths for portable evidence logs."""
    try:
        return path.resolve().relative_to(REPO_ROOT).as_posix()
    except ValueError:
        return str(path.resolve())


def first_mismatch(expected: bytes, actual: bytes) -> str:
    """Describe the first differing byte, or a length mismatch."""
    common_length = min(len(expected), len(actual))

    for index in range(common_length):
        if expected[index] != actual[index]:
            return (
                f"first mismatch at byte index {index}: "
                f"expected 0x{expected[index]:02X}, "
                f"got 0x{actual[index]:02X}"
            )

    if len(expected) != len(actual):
        return (
            f"length mismatch: expected {len(expected)} bytes, "
            f"got {len(actual)} bytes"
        )

    return "no byte mismatch found"


def load_vector(path: Path) -> dict[str, Any]:
    """Load one vector and validate its structure and expected byte image."""
    try:
        with path.open("r", encoding="utf-8") as vector_file:
            vector = json.load(vector_file)
    except json.JSONDecodeError as exc:
        raise ValueError(
            f"invalid JSON at line {exc.lineno}, column {exc.colno}: {exc.msg}"
        ) from exc

    if not isinstance(vector, dict):
        raise ValueError("the JSON root must be an object")

    test_id = vector.get("test_id")
    if not isinstance(test_id, str) or not test_id.strip():
        raise ValueError("missing or invalid 'test_id'")

    event = vector.get("input")
    if not isinstance(event, dict):
        raise ValueError("'input' must be a JSON object")

    expected = vector.get("expected")
    if not isinstance(expected, dict):
        raise ValueError("'expected' must be a JSON object")

    missing_fields = sorted(EXPECTED_FIELD_NAMES - event.keys())
    extra_fields = sorted(event.keys() - EXPECTED_FIELD_NAMES)

    if missing_fields or extra_fields:
        details = []
        if missing_fields:
            details.append(f"missing input fields: {', '.join(missing_fields)}")
        if extra_fields:
            details.append(f"unexpected input fields: {', '.join(extra_fields)}")
        raise ValueError("; ".join(details))

    declared_length = expected.get("serialized_length_bytes")
    if type(declared_length) is not int:
        raise ValueError("'serialized_length_bytes' must be an integer")

    if declared_length != CANONICAL_SERIALIZED_LENGTH:
        raise ValueError(
            f"'serialized_length_bytes' must be {CANONICAL_SERIALIZED_LENGTH} "
            f"for a {PAYLOAD_WIDTH}-bit payload; got {declared_length}"
        )

    serialized_hex = expected.get("serialized_hex")
    if not isinstance(serialized_hex, str):
        raise ValueError("'serialized_hex' must be a hexadecimal string")

    # Require exactly two hexadecimal characters per byte.
    if len(serialized_hex) != declared_length * 2:
        raise ValueError(
            f"'serialized_hex' must contain {declared_length * 2} characters; "
            f"got {len(serialized_hex)}"
        )

    try:
        expected_bytes = bytes.fromhex(serialized_hex)
    except ValueError as exc:
        raise ValueError(f"'serialized_hex' is not valid hexadecimal: {exc}") from exc

    if len(expected_bytes) != declared_length:
        raise ValueError(
            f"decoded golden output has {len(expected_bytes)} bytes; "
            f"expected {declared_length}"
        )

    # A non-byte-aligned 465-bit payload has seven trailing zero-padding bits.
    padding_bits = (8 - (PAYLOAD_WIDTH % 8)) % 8
    if padding_bits:
        padding_mask = (1 << padding_bits) - 1
        if expected_bytes[-1] & padding_mask:
            raise ValueError(
                "golden output has nonzero padding bits in its final byte: "
                f"0x{expected_bytes[-1]:02X}"
            )

    vector["_expected_bytes"] = expected_bytes
    return vector


def run_vector(path: Path) -> tuple[bool, str]:
    """Run one golden vector and return its status and message."""
    try:
        vector = load_vector(path)
        test_id = vector["test_id"]
        expected_bytes: bytes = vector["_expected_bytes"]

        try:
            actual_bytes = serialize_event(vector["input"])
        except (KeyError, TypeError, ValueError) as exc:
            return False, f"{test_id}: FAIL — serializer rejected input: {exc}"

        if not isinstance(actual_bytes, (bytes, bytearray)):
            return False, (
                f"{test_id}: FAIL — serialize_event returned "
                f"{type(actual_bytes).__name__}, not bytes"
            )

        actual_bytes = bytes(actual_bytes)
        if actual_bytes != expected_bytes:
            return False, f"{test_id}: FAIL — {first_mismatch(expected_bytes, actual_bytes)}"

        return True, f"{test_id}: PASS ({len(actual_bytes)} bytes)"

    except (OSError, ValueError) as exc:
        return False, f"{path.name}: INVALID VECTOR — {exc}"


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Run all JSON golden vectors against the Python event serializer."
    )
    parser.add_argument(
        "--vectors-dir",
        type=Path,
        default=DEFAULT_VECTORS_DIR,
        help=f"Directory containing gv*.json files (default: {DEFAULT_VECTORS_DIR})",
    )
    args = parser.parse_args()

    vectors_dir = args.vectors_dir.expanduser().resolve()
    if not vectors_dir.is_dir():
        print(f"ERROR: test-vector directory does not exist: {vectors_dir}", file=sys.stderr)
        return 2

    vector_files = sorted(vectors_dir.glob("gv*.json"))
    if not vector_files:
        print(f"ERROR: no gv*.json files found in {vectors_dir}", file=sys.stderr)
        return 2

    print(f"Golden-vector directory: {display_path(vectors_dir)}")
    print(f"Payload width: {PAYLOAD_WIDTH} bits")
    print(f"Expected serialized length: {CANONICAL_SERIALIZED_LENGTH} bytes")
    print("-" * 64)

    passed = 0
    failed = 0

    for vector_file in vector_files:
        success, message = run_vector(vector_file)
        print(message)
        if success:
            passed += 1
        else:
            failed += 1

    print("-" * 64)
    print(f"Summary: {passed} passed, {failed} failed, {len(vector_files)} total")

    if failed:
        print("GOLDEN-VECTOR REGRESSION: FAILED")
        return 1

    print("GOLDEN-VECTOR REGRESSION: PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
