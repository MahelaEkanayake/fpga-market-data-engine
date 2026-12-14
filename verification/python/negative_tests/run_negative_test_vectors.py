#!/usr/bin/env python3
"""Run every JSON negative test vector against the Python event serializer.

Run from the repository root:
    python3 verification/python/negative_tests/run_negative_test_vectors.py

The script also works when invoked from another working directory.
"""

from __future__ import annotations

import argparse
import builtins
import json
import sys
from pathlib import Path
from typing import Any


# --------------------------------------------------
# 1. Project paths and imports
# --------------------------------------------------

REPO_ROOT = Path(__file__).resolve().parents[3]
PYTHON_MODULE_DIR = REPO_ROOT / "software" / "python"
DEFAULT_VECTORS_DIR = REPO_ROOT / "verification" / "vectors" / "negative_test_vectors"

sys.path.insert(0, str(PYTHON_MODULE_DIR))

try:
    from event_serializer import FIELD_LAYOUT, pack_event_payload
except ImportError as exc:
    raise SystemExit(
        "Could not import the project serializer. Expected to find "
        f"event_serializer.py in: {PYTHON_MODULE_DIR}\n"
        f"Import error: {exc}"
    ) from exc


EXPECTED_FIELD_NAMES = {name for name, _width in FIELD_LAYOUT}


def display_path(path: Path) -> str:
    """Return repository-relative paths for portable evidence logs."""
    try:
        return path.resolve().relative_to(REPO_ROOT).as_posix()
    except ValueError:
        return str(path.resolve())


# --------------------------------------------------
# 2. Load and validate negative test vectors
# --------------------------------------------------

def load_vector(path: Path) -> dict[str, Any]:
    """Load one negative test vector and validate its structure."""

    try:
        with path.open("r", encoding="utf-8") as vector_file:
            vector = json.load(vector_file)

    except json.JSONDecodeError as exc:
        raise ValueError(
            f"invalid JSON at line {exc.lineno}, "
            f"column {exc.colno}: {exc.msg}"
        ) from exc

    if not isinstance(vector, dict):
        raise ValueError("the JSON root must be an object")

    test_id = vector.get("test_id")

    if not isinstance(test_id, str) or not test_id.strip():
        raise ValueError("missing or invalid 'test_id'")

    description = vector.get("description")

    if not isinstance(description, str) or not description.strip():
        raise ValueError("missing or invalid 'description'")

    event = vector.get("input")

    if not isinstance(event, dict):
        raise ValueError("'input' must be a JSON object")

    expected = vector.get("expected")

    if not isinstance(expected, dict):
        raise ValueError("'expected' must be a JSON object")

    exception_name = expected.get("exception")

    if not isinstance(exception_name, str):
        raise ValueError("'expected.exception' must be a string")

    # Only accept actual built-in exception classes.
    exception_class = getattr(builtins, exception_name, None)

    if (
        not isinstance(exception_class, type)
        or not issubclass(exception_class, Exception)
    ):
        raise ValueError(
            f"invalid expected exception class: {exception_name}"
        )

    error_message = expected.get("error_message_contains")

    if not isinstance(error_message, str) or not error_message:
        raise ValueError(
            "'expected.error_message_contains' must be a nonempty string"
        )

    vector["_expected_exception"] = exception_class

    return vector


# --------------------------------------------------
# 3. Execute one negative test
# --------------------------------------------------

def run_vector(path: Path) -> tuple[bool, str]:
    """Execute one negative test and verify its expected exception."""

    try:
        vector = load_vector(path)

    except (OSError, ValueError) as exc:
        return False, f"{path.name}: INVALID VECTOR — {exc}"

    test_id = vector["test_id"]
    description = vector["description"]
    event = vector["input"]

    expected_exception = vector["_expected_exception"]
    expected_message = vector["expected"]["error_message_contains"]

    try:
        pack_event_payload(event)

    except Exception as exc:

        # Check the exception class.
        if not isinstance(exc, expected_exception):
            return False, (
                f"{test_id}: FAIL — "
                f"expected {expected_exception.__name__}, "
                f"got {type(exc).__name__}: {exc}"
            )

        # Check the error message identifies the expected field.
        if expected_message not in str(exc):
            return False, (
                f"{test_id}: FAIL — incorrect error message; "
                f"expected message containing '{expected_message}', "
                f"got '{exc}'"
            )

        return True, (
            f"{test_id}: PASS — "
            f"{expected_exception.__name__} correctly raised"
        )

    else:
        return False, (
            f"{test_id}: FAIL — invalid input was accepted; "
            f"expected {expected_exception.__name__}"
        )


# --------------------------------------------------
# 4. Main test runner
# --------------------------------------------------

def main() -> int:

    parser = argparse.ArgumentParser(
        description=(
            "Run all JSON negative test vectors "
            "against the Python event serializer."
        )
    )

    parser.add_argument(
        "--vectors-dir",
        type=Path,
        default=DEFAULT_VECTORS_DIR,
        help=(
            "Directory containing nt*.json files "
            f"(default: {DEFAULT_VECTORS_DIR})"
        ),
    )

    args = parser.parse_args()

    vectors_dir = args.vectors_dir.expanduser().resolve()

    if not vectors_dir.is_dir():
        print(
            f"ERROR: negative-test directory does not exist: "
            f"{vectors_dir}",
            file=sys.stderr,
        )
        return 2

    vector_files = sorted(vectors_dir.glob("nt*.json"))

    if not vector_files:
        print(
            f"ERROR: no nt*.json files found in {vectors_dir}",
            file=sys.stderr,
        )
        return 2

    print("=" * 68)
    print("NEGATIVE TEST REGRESSION")
    print("=" * 68)

    print(f"Negative-test directory: {display_path(vectors_dir)}")
    print(f"Serializer: {display_path(PYTHON_MODULE_DIR / 'event_serializer.py')}")
    print(f"Defined fields: {len(FIELD_LAYOUT)}")

    print("-" * 68)

    passed = 0
    failed = 0

    for vector_file in vector_files:

        success, message = run_vector(vector_file)

        print(message)

        if success:
            passed += 1
        else:
            failed += 1

    total = len(vector_files)

    print("-" * 68)
    print(f"Total tests: {total}")
    print(f"Passed:      {passed}")
    print(f"Failed:      {failed}")
    print("=" * 68)

    if failed:
        print("NEGATIVE TEST REGRESSION: FAILED")
        return 1

    print("NEGATIVE TEST REGRESSION: PASSED")

    return 0


# --------------------------------------------------
# 5. Program entry point
# --------------------------------------------------

if __name__ == "__main__":
    raise SystemExit(main())
