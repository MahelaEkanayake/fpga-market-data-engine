#!/usr/bin/env python3
"""PROT-013: automated Draft 2020-12 schema regression over checked-in event fixtures."""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[3]
VECTOR_ROOT = REPO_ROOT / "verification" / "vectors" / "protocol_test_vectors"
SCHEMA_PATH = REPO_ROOT / "verification" / "schemas" / "normalized_event_v1.schema.json"

EVENT_FIELDS = {
    "event_type", "order_reference_number", "new_order_reference_number",
    "side", "price", "quantity", "execution_price", "match_number",
    "event_flags", "feed_sequence_number", "exchange_timestamp",
    "internal_stream_session_id",
}


def fail(message: str) -> None:
    print(f"FAIL: {message}", file=sys.stderr)
    raise SystemExit(1)


def collect_events(node: Any, location: str = "$"):
    if isinstance(node, dict):
        if EVENT_FIELDS.issubset(node):
            yield location, node
        for key, value in node.items():
            yield from collect_events(value, f"{location}.{key}")
    elif isinstance(node, list):
        for index, value in enumerate(node):
            yield from collect_events(value, f"{location}[{index}]")


def expected_schema_outcome(relative: Path, location: str, event: dict) -> tuple[str, str]:
    suite = relative.parts[0]
    test_id = str(event.get("test_id", ""))
    if suite in {"prot009", "prot010"}:
        return "REJECT", "unsupported code/reserved-field negative fixture"
    if suite == "prot011":
        # Draft 2020-12 cannot compare two instance properties for inequality.
        # The semantic oracle and production validator enforce this REPLACE rule.
        if relative.stem == "prot_011_027":
            return "SCHEMA_EXCEPTION_ACCEPT", "Draft 2020-12 cannot compare old/new instance properties for inequality"
        return "REJECT", "event-specific semantic-negative fixture"
    if suite == "prot012" and ".invalid_cases[" in location:
        return "REJECT", "metadata range/type negative fixture"
    return "ACCEPT", "valid structure/range fixture; runtime session match is checked separately"


def main() -> int:
    try:
        from jsonschema import Draft202012Validator
    except ImportError:
        print("BLOCKED: install the schema dependency with: sudo apt install python3-jsonschema",
              file=sys.stderr)
        return 2

    if not SCHEMA_PATH.is_file():
        fail(f"missing schema: {SCHEMA_PATH}")
    try:
        schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
        Draft202012Validator.check_schema(schema)
    except Exception as exc:
        fail(f"schema meta-validation failed: {exc}")

    validator = Draft202012Validator(schema)
    fixtures = sorted(VECTOR_ROOT.glob("prot*/*.json"))
    if not fixtures:
        fail(f"no protocol fixtures found under {VECTOR_ROOT}")

    counts = {"PASS_VALID": 0, "PASS_INVALID": 0, "EXPECTED_EXCEPTION": 0}
    event_count = 0
    failures: list[str] = []
    seen_locations: set[tuple[str, str]] = set()

    for fixture in fixtures:
        relative = fixture.relative_to(VECTOR_ROOT)
        try:
            document = json.loads(fixture.read_text(encoding="utf-8"))
        except Exception as exc:
            failures.append(f"{relative}: invalid JSON: {exc}")
            continue

        events = list(collect_events(document))
        for location, event in events:
            key = (relative.as_posix(), location)
            if key in seen_locations:
                failures.append(f"{relative}:{location}: duplicate discovered event")
                continue
            seen_locations.add(key)
            event_count += 1
            expected, reason = expected_schema_outcome(relative, location, event)
            errors = sorted(validator.iter_errors(event),
                            key=lambda error: (list(error.absolute_path), error.message))
            valid = not errors
            if expected == "SCHEMA_EXCEPTION_ACCEPT":
                if valid:
                    counts["EXPECTED_EXCEPTION"] += 1
                else:
                    failures.append(
                        f"{relative}:{location}: documented schema exception was unexpectedly rejected"
                    )
            elif valid == (expected == "ACCEPT"):
                bucket = "PASS_VALID" if valid else "PASS_INVALID"
                counts[bucket] += 1
            else:
                detail = "; ".join(
                    f"{list(error.absolute_path)}: {error.message}" for error in errors[:3]
                ) or "schema accepted fixture expected to be rejected"
                failures.append(
                    f"{relative}:{location}: expected schema {expected}, got "
                    f"{'ACCEPT' if valid else 'REJECT'} ({reason}); {detail}"
                )

    if event_count == 0:
        failures.append("no normalized-event objects discovered in protocol fixtures")

    print("PROT-013 — Automated normalized-event JSON Schema fixture regression")
    print(f"Schema: {SCHEMA_PATH.relative_to(REPO_ROOT)}")
    print(f"Fixtures scanned: {len(fixtures)}")
    print(f"Normalized-event instances: {event_count}")
    print(f"Valid fixtures accepted: {counts['PASS_VALID']}")
    print(f"Invalid fixtures rejected: {counts['PASS_INVALID']}")
    print(f"Documented REPLACE inequality exception: {counts['EXPECTED_EXCEPTION']}")
    if failures:
        for failure in failures:
            print(f"FAIL: {failure}", file=sys.stderr)
        print(f"PROT-013: FAIL ({len(failures)} discrepancies)")
        return 1
    print("Schema meta-validation: PASS")
    print("PROT-013: PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
