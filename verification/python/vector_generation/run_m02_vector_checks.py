#!/usr/bin/env python3
"""Verify deterministic M0.2 vectors, every ABI field boundary and profile gates."""
from __future__ import annotations

import hashlib
import json
import sys
from enum import IntEnum
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[3]
GEN_DIR = Path(__file__).resolve().parent
VECTOR_PATH = (
    REPO_ROOT / "verification" / "vectors" / "generated_vectors" /
    "normalized_event_v1" / "m02_generated_events_v1.json"
)
SCHEMA_PATH = REPO_ROOT / "verification" / "schemas" / "normalized_event_v1.schema.json"

sys.path.insert(0, str(REPO_ROOT / "software" / "python"))
sys.path.insert(0, str(REPO_ROOT / "verification" / "python" / "protocol_tests"))
sys.path.insert(0, str(GEN_DIR))

from event_serializer import (  # noqa: E402
    FIELD_LAYOUT, PAYLOAD_WIDTH, PADDING_BITS, SERIALIZED_LENGTH,
    pack_event_payload, validate_and_serialize_event, validate_normalized_event,
)
from common import event_contract_errors, reference_serialize, check_canonical_image  # noqa: E402
from generate_m02_vectors import (  # noqa: E402
    DEFAULT_PER_OPERATION, DEFAULT_SEED, GENERATOR_VERSION, OPERATION_NAMES,
    VECTOR_VERSION, build_dataset, build_event, canonical_json,
)


def require(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def read_json(path: Path) -> dict[str, Any]:
    obj = json.loads(path.read_text(encoding="utf-8"))
    require(isinstance(obj, dict), f"{path}: JSON root must be an object")
    return obj


def run_field_boundary_checks() -> tuple[int, int, int]:
    """Check maximum acceptance and malformed values independently for all fields."""
    max_accepts = 0
    malformed_rejections = 0
    missing_rejections = 0

    for field_index, (field_name, width) in enumerate(FIELD_LAYOUT):
        maximum = (1 << width) - 1
        base = {name: 0 for name, _bits in FIELD_LAYOUT}
        base[field_name] = maximum
        packed = pack_event_payload(base)
        shift = sum(bits for _name, bits in FIELD_LAYOUT[field_index + 1:])
        require(packed == (maximum << shift),
                f"{field_name}: maximum-value bit offset/field ordering mismatch")
        max_accepts += 1

        for invalid, label, expected_exception in (
            (-1, "negative", ValueError),
            (1 << width, "overflow", ValueError),
            (True, "boolean", TypeError),
            (1.5, "float", TypeError),
        ):
            candidate = dict(base)
            candidate[field_name] = invalid
            rejected = False
            try:
                pack_event_payload(candidate)
            except expected_exception:
                rejected = True
            require(rejected, f"{field_name}: {label} value was not rejected as {expected_exception.__name__}")
            malformed_rejections += 1

        candidate = dict(base)
        candidate.pop(field_name)
        try:
            pack_event_payload(candidate)
        except KeyError:
            missing_rejections += 1
        else:
            raise AssertionError(f"{field_name}: missing field was not rejected")

    return max_accepts, malformed_rejections, missing_rejections




def run_generator_argument_checks() -> int:
    """Ensure the public event builder rejects Boolean and invalid parameters."""
    cases = (
        ("Boolean event_type", (True, 0, DEFAULT_SEED), TypeError),
        ("Boolean index", (1, True, DEFAULT_SEED), TypeError),
        ("negative index", (1, -1, DEFAULT_SEED), ValueError),
        ("Boolean seed", (1, 0, True), TypeError),
        ("seed overflow", (1, 0, 1 << 64), ValueError),
        ("unsupported event code", (7, 0, DEFAULT_SEED), ValueError),
    )
    for label, args, expected_exception in cases:
        try:
            build_event(*args)
        except expected_exception:
            continue
        except Exception as exc:  # preserve useful failure context
            raise AssertionError(
                f"generator {label}: expected {expected_exception.__name__}, "
                f"received {type(exc).__name__}"
            ) from exc
        raise AssertionError(
            f"generator {label}: expected {expected_exception.__name__}, no exception raised"
        )
    return len(cases)


def valid_add_event() -> dict[str, int]:
    return {
        "event_type": 1,
        "order_reference_number": 1001,
        "new_order_reference_number": 0,
        "side": 0,
        "price": 2500,
        "quantity": 100,
        "execution_price": 0,
        "match_number": 0,
        "event_flags": 0,
        "feed_sequence_number": 1,
        "exchange_timestamp": 1,
        "internal_stream_session_id": 1,
    }


class _SampleEventCode(IntEnum):
    ADD = 0x01


def run_integer_enum_checks() -> int:
    """Keep int-subclass compatibility while continuing to reject bool values."""
    plain_event = valid_add_event()
    enum_event = dict(plain_event)
    enum_event["event_type"] = _SampleEventCode.ADD

    validate_normalized_event(enum_event)
    require(pack_event_payload(enum_event) == pack_event_payload(plain_event),
            "IntEnum event code did not serialize identically to its integer value")
    require(validate_and_serialize_event(enum_event) == validate_and_serialize_event(plain_event),
            "IntEnum event code did not pass semantic serialization identically")
    return 2


def run_reserved_and_timestamp_checks() -> tuple[int, int]:
    reserved_names = ("execution_price", "match_number", "event_flags")
    for field_name in reserved_names:
        event = valid_add_event()
        event[field_name] = 1
        oracle_errors = event_contract_errors(event)
        require(any(field_name in message and "zero" in message for message in oracle_errors),
                f"independent oracle did not identify reserved field {field_name}")
        rejected = False
        try:
            validate_and_serialize_event(event)
        except ValueError as exc:
            rejected = field_name in str(exc) and "zero" in str(exc)
        require(rejected, f"production semantic gate did not reject reserved field {field_name}")

    timestamp_event = valid_add_event()
    timestamp_event["exchange_timestamp"] = 1 << 48
    require(any("48-bit" in item for item in event_contract_errors(timestamp_event)),
            "independent oracle did not reject timestamp above 48 bits")
    rejected_timestamp = False
    try:
        validate_and_serialize_event(timestamp_event)
    except ValueError as exc:
        rejected_timestamp = "48-bit" in str(exc)
    require(rejected_timestamp, "production semantic gate accepted a timestamp above 48 bits")
    return len(reserved_names), 1


def run() -> int:
    dataset = read_json(VECTOR_PATH)
    expected_bytes = canonical_json(build_dataset(DEFAULT_SEED, DEFAULT_PER_OPERATION))
    actual_bytes = VECTOR_PATH.read_bytes()
    require(actual_bytes == expected_bytes,
            "checked-in generated vector corpus is not byte-for-byte reproducible")

    generator_source = (GEN_DIR / "generate_m02_vectors.py").read_bytes()
    generator_hash = hashlib.sha256(generator_source).hexdigest()
    require(dataset["generator"]["source_sha256"] == generator_hash,
            "generator source SHA-256 in vector metadata is stale")
    require(dataset["generator"]["version"] == GENERATOR_VERSION,
            "generator version does not match this runner")
    require(dataset["vector_version"] == VECTOR_VERSION,
            "vector version does not match this runner")
    require(dataset["generator"]["seed"] == DEFAULT_SEED,
            "vector corpus seed differs from the approved default")
    require(dataset["contract"]["payload_width_bits"] == PAYLOAD_WIDTH == 465,
            "generated corpus payload width differs from the event ABI")
    require(dataset["contract"]["serialized_length_bytes"] == SERIALIZED_LENGTH == 59,
            "generated corpus serialized length differs from the event ABI")
    require(dataset["contract"]["padding_bits"] == PADDING_BITS == 7,
            "generated corpus padding contract differs from the event ABI")

    try:
        from jsonschema import Draft202012Validator
    except ImportError as exc:
        raise RuntimeError("jsonschema is required; install requirements-dev.txt") from exc
    schema = read_json(SCHEMA_PATH)
    Draft202012Validator.check_schema(schema)
    schema_validator = Draft202012Validator(schema)

    vectors = dataset.get("vectors")
    require(isinstance(vectors, list), "generated corpus 'vectors' must be an array")
    expected_count = len(OPERATION_NAMES) * DEFAULT_PER_OPERATION
    require(len(vectors) == expected_count,
            f"expected {expected_count} generated vectors, found {len(vectors)}")

    operation_counts = {name: 0 for name in OPERATION_NAMES.values()}
    seen_test_ids: set[str] = set()
    seen_ids: set[int] = set()
    previous_sequence: int | None = None
    sequence_gaps = 0
    for vector in vectors:
        test_id = vector.get("test_id")
        operation = vector.get("operation")
        event = vector.get("input")
        expected = vector.get("expected")
        require(isinstance(test_id, str) and test_id, "generated vector has no test_id")
        require(test_id not in seen_test_ids, f"duplicate generated test_id: {test_id}")
        seen_test_ids.add(test_id)
        require(operation in operation_counts, f"{test_id}: unsupported operation label")
        require(isinstance(event, dict), f"{test_id}: input must be an object")
        require(isinstance(expected, dict), f"{test_id}: expected must be an object")
        operation_counts[operation] += 1
        operation_code = next(code for code, name in OPERATION_NAMES.items() if name == operation)
        require(event.get("event_type") == operation_code,
                f"{test_id}: operation label does not match normalized event_type")
        require(expected.get("padding_bits") == PADDING_BITS and expected.get("padding_value") == 0,
                f"{test_id}: expected padding metadata mismatch")

        schema_errors = list(schema_validator.iter_errors(event))
        require(not schema_errors,
                f"{test_id}: JSON Schema rejected event: {schema_errors[0].message if schema_errors else ''}")
        semantic_errors = event_contract_errors(event)
        require(not semantic_errors, f"{test_id}: independent protocol oracle errors: {semantic_errors}")

        payload = pack_event_payload(event)
        require(payload.bit_length() <= PAYLOAD_WIDTH,
                f"{test_id}: packed payload exceeds {PAYLOAD_WIDTH} bits")
        independent_image = reference_serialize(event)
        production_image = validate_and_serialize_event(event)
        expected_image = bytes.fromhex(expected["serialized_hex"])
        require(len(expected_image) == SERIALIZED_LENGTH,
                f"{test_id}: expected image is not {SERIALIZED_LENGTH} bytes")
        require(expected["payload_width_bits"] == PAYLOAD_WIDTH,
                f"{test_id}: expected payload-width metadata mismatch")
        require(expected["serialized_length_bytes"] == SERIALIZED_LENGTH,
                f"{test_id}: expected serialized-length metadata mismatch")
        require(independent_image == expected_image,
                f"{test_id}: stored output differs from independent protocol serializer")
        require(production_image == expected_image,
                f"{test_id}: production semantic serializer differs from stored output")
        check_canonical_image(production_image)
        require((production_image[-1] & 0x7F) == 0,
                f"{test_id}: seven low-order padding bits are not zero")

        order_id = event["order_reference_number"]
        require(order_id not in seen_ids, f"{test_id}: duplicate generated old order ID")
        seen_ids.add(order_id)

        sequence = event["feed_sequence_number"]
        if previous_sequence is not None:
            require(sequence > previous_sequence,
                    f"{test_id}: feed sequence is not strictly increasing")
            if sequence - previous_sequence > 1:
                sequence_gaps += 1
        previous_sequence = sequence

        require(event["execution_price"] == 0 and event["match_number"] == 0 and event["event_flags"] == 0,
                f"{test_id}: reserved-zero fields are not zero")
    require(all(count == DEFAULT_PER_OPERATION for count in operation_counts.values()),
            f"operation distribution is not balanced: {operation_counts}")
    require(len(seen_test_ids) == expected_count,
            f"expected {expected_count} unique test IDs, found {len(seen_test_ids)}")
    require(sequence_gaps > 0,
            "generated feed sequences should be increasing but non-contiguous after filtering")

    # Corrupt one canonical padding bit and prove the independent checker rejects it.
    first_image = bytearray.fromhex(vectors[0]["expected"]["serialized_hex"])
    first_image[-1] |= 0x01
    padding_mutation_rejected = False
    try:
        check_canonical_image(bytes(first_image))
    except AssertionError:
        padding_mutation_rejected = True
    require(padding_mutation_rejected, "non-zero padding-bit mutation was not rejected")

    generator_argument_checks = run_generator_argument_checks()
    max_accepts, malformed_rejections, missing_rejections = run_field_boundary_checks()
    reserved_rejections, timestamp_rejections = run_reserved_and_timestamp_checks()
    integer_enum_checks = run_integer_enum_checks()

    print("M0.2 deterministic normalized-event vector checks: PASS")
    print(f"Vector set: {dataset['vector_set_id']} v{dataset['vector_version']}")
    print(f"Generator: {dataset['generator']['name']} v{dataset['generator']['version']}")
    print(f"Generator seed: {dataset['generator']['seed']}")
    print(f"Generator source SHA-256: {generator_hash}")
    print(f"Vector corpus SHA-256: {hashlib.sha256(actual_bytes).hexdigest()}")
    print(f"Generated event-profile records accepted: {len(vectors)}")
    print(f"Per-operation coverage: {operation_counts}")
    print(f"Unique test IDs: {len(seen_test_ids)}/{expected_count}")
    print(f"Strictly increasing source sequence: PASS ({sequence_gaps} non-contiguous gaps)")
    print(f"Generator argument/type guards: {generator_argument_checks}/6")
    print(f"Field max/offset checks: {max_accepts}/{len(FIELD_LAYOUT)}")
    print(f"Field negative/overflow/Boolean/float rejections: {malformed_rejections}/48")
    print(f"Missing-field rejections: {missing_rejections}/{len(FIELD_LAYOUT)}")
    print(f"Reserved-zero fields rejected: {reserved_rejections}/3")
    print(f"48-bit source timestamp overflow rejected: {timestamp_rejections}/1")
    print(f"IntEnum compatibility checks: {integer_enum_checks}/2")
    print("Seven-bit padding and non-zero padding mutation: PASS")
    print("Canonical bytes: independent reference and production serializer agree")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(run())
    except (AssertionError, OSError, ValueError, KeyError, TypeError, RuntimeError, json.JSONDecodeError) as exc:
        print(f"M0.2 generated-vector checks: FAIL — {exc}", file=sys.stderr)
        raise SystemExit(1)
