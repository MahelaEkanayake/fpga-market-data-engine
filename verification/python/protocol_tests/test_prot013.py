#!/usr/bin/env python3
"""PROT-013: automated Draft 2020-12 schema regression over checked-in event fixtures."""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any, Iterator

REPO_ROOT = Path(__file__).resolve().parents[3]
VECTOR_ROOT = REPO_ROOT / "verification" / "vectors" / "protocol_test_vectors"
NEGATIVE_VECTOR_ROOT = REPO_ROOT / "verification" / "vectors" / "negative_test_vectors"
SCHEMA_PATH = REPO_ROOT / "verification" / "schemas" / "normalized_event_v1.schema.json"
MANIFEST_PATH = REPO_ROOT / "verification" / "traceability" / "prot013_schema_regression_manifest_v1.json"
MANIFEST_SCHEMA_PATH = REPO_ROOT / "verification" / "schemas" / "prot013_schema_regression_manifest_v1.schema.json"

EVENT_FIELDS = {
    "event_type", "order_reference_number", "new_order_reference_number",
    "side", "price", "quantity", "execution_price", "match_number",
    "event_flags", "feed_sequence_number", "exchange_timestamp",
    "internal_stream_session_id",
}

def load_manifest() -> dict[str, Any]:
    """Load the versioned PROT-013 fixture inventory and exception policy."""
    try:
        from jsonschema import Draft202012Validator
    except ImportError as exc:
        raise RuntimeError("PROT-013 requires jsonschema; install requirements-dev.txt") from exc
    if not MANIFEST_PATH.is_file() or not MANIFEST_SCHEMA_PATH.is_file():
        raise RuntimeError("PROT-013 manifest or its schema is missing")
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    manifest_schema = json.loads(MANIFEST_SCHEMA_PATH.read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(manifest_schema)
    errors = list(Draft202012Validator(manifest_schema).iter_errors(manifest))
    if errors:
        details = "; ".join(error.message for error in errors[:5])
        raise RuntimeError(f"PROT-013 manifest does not match its schema: {details}")
    return manifest


# Manifest loading is deferred until main() so an absent optional dependency
# is reported as BLOCKED rather than failing while the module is imported.
MANIFEST: dict[str, Any] | None = None
EXPECTED_PROTOCOL_FIXTURE_COUNT = 0
EXPECTED_PROTOCOL_EVENT_COUNT = 0
EXPECTED_PROT001_EVENT_COUNT = 0
EXPECTED_NEGATIVE_FIXTURE_IDS: set[str] = set()
SCHEMA_EXCEPTION_FIXTURES: set[str] = set()


def fail(message: str) -> None:
    print(f"FAIL: {message}", file=sys.stderr)
    raise SystemExit(1)


def collect_events(node: Any, location: str = "$") -> Iterator[tuple[str, dict[str, Any]]]:
    """Find normalized-event candidates, including malformed partial objects.

    A dictionary is considered event-like when it contains event_type or at
    least four normalized-event field names. This catches partial event
    objects without mistaking protocol field-domain metadata for an event.
    """
    if isinstance(node, dict):
        candidate_fields = EVENT_FIELDS.intersection(node)
        if "event_type" in node or len(candidate_fields) >= 4:
            yield location, node
        for key, value in node.items():
            yield from collect_events(value, f"{location}.{key}")
    elif isinstance(node, list):
        for index, value in enumerate(node):
            yield from collect_events(value, f"{location}[{index}]")


def format_errors(errors: list[Any]) -> str:
    return "; ".join(
        f"{list(error.absolute_path)}: {error.message}" for error in errors[:4]
    ) or "schema accepted fixture expected to be rejected"


def expected_schema_outcome(relative: Path, location: str) -> tuple[str, str]:
    suite = relative.parts[0]
    if suite in {"prot009", "prot010"}:
        return "REJECT", "unsupported code/reserved-field/additional-property negative fixture"
    if suite == "prot011":
        # Draft 2020-12 cannot compare two instance properties for inequality.
        # The independent protocol oracle and production validator enforce it.
        if relative.as_posix() in SCHEMA_EXCEPTION_FIXTURES:
            return "SCHEMA_EXCEPTION_ACCEPT", "REPLACE old/new ID inequality needs semantic validation"
        return "REJECT", "event-specific semantic-negative fixture"
    if suite == "prot012" and ".invalid_cases[" in location:
        return "REJECT", "metadata range/type negative fixture"
    return "ACCEPT", "valid structure/range fixture; runtime session match is checked separately"


def main() -> int:
    try:
        from jsonschema import Draft202012Validator
    except ImportError:
        print("BLOCKED: install project development dependencies with: python3 -m pip install -r requirements-dev.txt",
              file=sys.stderr)
        return 2

    global MANIFEST, EXPECTED_PROTOCOL_FIXTURE_COUNT, EXPECTED_PROTOCOL_EVENT_COUNT
    global EXPECTED_PROT001_EVENT_COUNT, EXPECTED_NEGATIVE_FIXTURE_IDS, SCHEMA_EXCEPTION_FIXTURES
    try:
        MANIFEST = load_manifest()
    except (ImportError, RuntimeError, OSError, json.JSONDecodeError) as exc:
        print(f"BLOCKED: {exc}; install/check requirements-dev.txt and PROT-013 manifest files",
              file=sys.stderr)
        return 2
    EXPECTED_PROTOCOL_FIXTURE_COUNT = MANIFEST["expected_protocol_fixture_count"]
    EXPECTED_PROTOCOL_EVENT_COUNT = MANIFEST["expected_protocol_event_count"]
    EXPECTED_PROT001_EVENT_COUNT = MANIFEST["prot001_expected_event_count"]
    EXPECTED_NEGATIVE_FIXTURE_IDS = set(MANIFEST["expected_negative_fixture_ids"])
    SCHEMA_EXCEPTION_FIXTURES = set(MANIFEST["documented_schema_exception_fixtures"])

    if not SCHEMA_PATH.is_file():
        fail(f"missing schema: {SCHEMA_PATH}")
    if not MANIFEST_PATH.is_file() or not MANIFEST_SCHEMA_PATH.is_file():
        fail("missing versioned PROT-013 manifest or manifest schema")
    try:
        schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
        Draft202012Validator.check_schema(schema)
    except Exception as exc:
        fail(f"schema meta-validation failed: {exc}")

    if MANIFEST["schema_path"] != SCHEMA_PATH.relative_to(REPO_ROOT).as_posix():
        fail("PROT-013 manifest schema_path does not match the loaded normalized-event schema")

    validator = Draft202012Validator(schema)
    protocol_fixtures = sorted(REPO_ROOT.glob(MANIFEST["protocol_fixture_glob"]))
    if len(protocol_fixtures) != EXPECTED_PROTOCOL_FIXTURE_COUNT:
        fail(f"protocol fixture inventory changed: expected {EXPECTED_PROTOCOL_FIXTURE_COUNT}, "
             f"found {len(protocol_fixtures)}; review fixture expectations and update guards")

    counts = {"PASS_VALID": 0, "PASS_INVALID": 0, "EXPECTED_EXCEPTION": 0}
    failures: list[str] = []
    protocol_event_count = 0
    prot001_event_count = 0
    total_event_count = 0
    seen_locations: set[tuple[str, str]] = set()

    for fixture in protocol_fixtures:
        relative = fixture.relative_to(VECTOR_ROOT)
        try:
            document = json.loads(fixture.read_text(encoding="utf-8"))
        except Exception as exc:
            failures.append(f"{relative}: invalid JSON: {exc}")
            continue

        for location, event in collect_events(document):
            key = (relative.as_posix(), location)
            if key in seen_locations:
                failures.append(f"{relative}:{location}: duplicate discovered event")
                continue
            seen_locations.add(key)
            protocol_event_count += 1
            total_event_count += 1
            if relative.parts[0] == "prot001":
                prot001_event_count += 1

            missing = EVENT_FIELDS - set(event)
            if missing:
                failures.append(f"{relative}:{location}: normalized-event candidate missing "
                                f"required field(s): {', '.join(sorted(missing))}")
                continue

            expected, reason = expected_schema_outcome(relative, location)
            errors = sorted(validator.iter_errors(event),
                            key=lambda error: (list(error.absolute_path), error.message))
            valid = not errors
            if expected == "SCHEMA_EXCEPTION_ACCEPT":
                if valid:
                    counts["EXPECTED_EXCEPTION"] += 1
                else:
                    failures.append(
                        f"{relative}:{location}: documented schema exception was unexpectedly "
                        f"rejected: {format_errors(errors)}"
                    )
            elif valid == (expected == "ACCEPT"):
                bucket = "PASS_VALID" if valid else "PASS_INVALID"
                counts[bucket] += 1
            else:
                failures.append(
                    f"{relative}:{location}: expected schema {expected}, got "
                    f"{'ACCEPT' if valid else 'REJECT'} ({reason}); {format_errors(errors)}"
                )

    if prot001_event_count != EXPECTED_PROT001_EVENT_COUNT:
        failures.append(f"PROT-001 valid-example inventory changed: expected {EXPECTED_PROT001_EVENT_COUNT}, found {prot001_event_count}")

    if protocol_event_count != EXPECTED_PROTOCOL_EVENT_COUNT:
        failures.append(f"protocol normalized-event inventory changed: expected "
                        f"{EXPECTED_PROTOCOL_EVENT_COUNT}, found {protocol_event_count}; "
                        "review fixture expectations and update guards")

    # NT fixtures live outside the PROT tree. Validate their raw `input` object
    # directly so each negative input proves its intended schema rule. The
    # float and Boolean event_type fixtures also produce the expected companion
    # enum error, so their metadata explicitly permits both `type` and `enum`.
    negative_fixtures = sorted(REPO_ROOT.glob(MANIFEST["negative_fixture_glob"]))
    discovered_negative_ids: set[str] = set()
    negative_rejected = 0
    negative_intended_rule_confirmed = 0
    negative_rule_results: list[str] = []
    for fixture in negative_fixtures:
        try:
            document = json.loads(fixture.read_text(encoding="utf-8"))
        except Exception as exc:
            failures.append(f"negative/{fixture.name}: invalid JSON: {exc}")
            continue
        test_id = str(document.get("test_id", ""))
        discovered_negative_ids.add(test_id)
        event = document.get("input")
        if not isinstance(event, dict):
            failures.append(f"negative/{fixture.name}: expected object at $.input")
            continue
        total_event_count += 1
        errors = sorted(validator.iter_errors(event),
                        key=lambda error: (list(error.absolute_path), error.message))
        schema_expected = document.get("schema_expected")
        if not isinstance(schema_expected, dict):
            failures.append(f"negative/{fixture.name}: missing schema_expected metadata")
            continue
        expected_validator = schema_expected.get("validator")
        expected_property = schema_expected.get("property")
        allowed_validators = schema_expected.get("allowed_validators", [expected_validator])
        if not isinstance(expected_validator, str) or not isinstance(expected_property, str):
            failures.append(f"negative/{fixture.name}: invalid schema_expected metadata")
            continue
        if (not isinstance(allowed_validators, list)
                or not all(isinstance(item, str) for item in allowed_validators)
                or len(set(allowed_validators)) != len(allowed_validators)
                or expected_validator not in allowed_validators):
            failures.append(
                f"negative/{fixture.name}: allowed_validators must be a unique string list "
                "containing the expected validator"
            )
            continue

        def error_targets_expected_property(error: Any) -> bool:
            if error.validator == "required":
                return (expected_property in error.validator_value
                        and expected_property in error.message)
            return list(error.absolute_path) == [expected_property]

        expected_errors = [
            error for error in errors
            if error.validator == expected_validator and error_targets_expected_property(error)
        ]
        unexpected_errors = [
            error for error in errors
            if error.validator not in allowed_validators
            or not error_targets_expected_property(error)
        ]
        observed_validators = {error.validator for error in errors}
        if not errors:
            failures.append(f"negative/{fixture.name}: schema unexpectedly accepted {test_id}")
        elif len(expected_errors) != 1:
            observed = [(error.validator, list(error.absolute_path), error.message)
                        for error in errors]
            failures.append(
                f"negative/{fixture.name}: expected exactly one {expected_validator!r} error "
                f"for {expected_property!r}; observed {observed!r}"
            )
        elif (unexpected_errors or len(errors) != len(allowed_validators)
              or observed_validators != set(allowed_validators)):
            failures.append(
                f"negative/{fixture.name}: expected exactly validator set "
                f"{sorted(allowed_validators)} for {expected_property!r}; observed "
                f"{sorted(observed_validators)}; unexpected errors: "
                f"{format_errors(unexpected_errors)}"
            )
        else:
            negative_rejected += 1
            negative_intended_rule_confirmed += 1
            counts["PASS_INVALID"] += 1
            negative_rule_results.append(
                f"{test_id}: {expected_validator} on {expected_property}"
            )

    if discovered_negative_ids != EXPECTED_NEGATIVE_FIXTURE_IDS:
        failures.append("negative fixture inventory changed: expected "
                        f"{sorted(EXPECTED_NEGATIVE_FIXTURE_IDS)}, found "
                        f"{sorted(discovered_negative_ids)}")
    if len(negative_fixtures) != len(EXPECTED_NEGATIVE_FIXTURE_IDS):
        failures.append(f"expected {len(EXPECTED_NEGATIVE_FIXTURE_IDS)} NT schema fixtures, "
                        f"found {len(negative_fixtures)}")
    if negative_rejected != len(EXPECTED_NEGATIVE_FIXTURE_IDS):
        failures.append(f"only {negative_rejected}/{len(EXPECTED_NEGATIVE_FIXTURE_IDS)} "
                        "NT negative inputs demonstrated their intended schema rule")

    print("PROT-013 — Automated normalized-event JSON Schema fixture regression")
    print(f"Schema: {SCHEMA_PATH.relative_to(REPO_ROOT)}")
    print(f"Protocol fixtures scanned: {len(protocol_fixtures)}")
    print(f"Protocol normalized-event instances: {protocol_event_count}")
    print(f"PROT-001 valid examples schema-checked: {prot001_event_count}/{EXPECTED_PROT001_EVENT_COUNT}")
    print(f"Fixture inventory contract: {MANIFEST_PATH.relative_to(REPO_ROOT)}")
    print(f"Documented schema exception fixtures: {len(SCHEMA_EXCEPTION_FIXTURES)}")
    print(f"NT negative fixtures schema-checked: {len(negative_fixtures)}")
    print(f"NT negative inputs rejected for intended schema rule: "
          f"{negative_intended_rule_confirmed}/{len(EXPECTED_NEGATIVE_FIXTURE_IDS)}")
    for rule_result in negative_rule_results:
        print(f"  {rule_result}")
    print(f"Total normalized-event instances schema-checked: {total_event_count}")
    print(f"Valid fixtures accepted: {counts['PASS_VALID']}")
    print(f"Invalid fixtures rejected: {counts['PASS_INVALID']}")
    print(f"Documented REPLACE inequality exception: {counts['EXPECTED_EXCEPTION']}")
    if failures:
        for failure in failures:
            print(f"FAIL: {failure}", file=sys.stderr)
        print(f"PROT-013: FAIL ({len(failures)} discrepancies)")
        return 1
    print("Schema meta-validation: PASS")
    print("Targeted enum, maximum, integer-type and required-field schema assertions: PASS")
    print("PROT-013: PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
