#!/usr/bin/env python3
"""Generate the versioned, deterministic M0.2 normalized-event corpus.

The generator uses SHA-256 counter derivation rather than ``random`` so the
same seed produces the same events independent of Python's PRNG helpers.
Expected bytes are constructed here with a small protocol-derived packer; the
production serializer is deliberately not imported by this module.

Examples (repository root):
    python3 verification/python/vector_generation/generate_m02_vectors.py --write
    python3 verification/python/vector_generation/generate_m02_vectors.py --check
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[3]
GENERATOR_PATH = Path(__file__).resolve()
DEFAULT_OUTPUT = (
    REPO_ROOT / "verification" / "vectors" / "generated_vectors" /
    "normalized_event_v1" / "m02_generated_events_v1.json"
)

GENERATOR_NAME = "m02_normalized_event_vector_generator"
GENERATOR_VERSION = "1.0.0"
VECTOR_SET_ID = "M02-NORMALIZED-EVENT-V1"
VECTOR_VERSION = "1.0.0"
DEFAULT_SEED = 20261214
DEFAULT_PER_OPERATION = 10
ALGORITHM = "sha256-counter-v1"

# This order is the normalized-event ABI order from Protocol §9.3.
FIELD_LAYOUT: tuple[tuple[str, int], ...] = (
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
PAYLOAD_WIDTH_BITS = sum(width for _name, width in FIELD_LAYOUT)
SERIALIZED_LENGTH_BYTES = 59
PADDING_BITS = 7
OPERATION_NAMES = {
    1: "ADD",
    2: "EXECUTE",
    3: "EXECUTE_WITH_PRICE",
    4: "CANCEL",
    5: "DELETE",
    6: "REPLACE",
}


def _source_sha256() -> str:
    return hashlib.sha256(GENERATOR_PATH.read_bytes()).hexdigest()


def _derive(seed: int, index: int, field_name: str, upper_inclusive: int) -> int:
    """Derive a stable integer in [0, upper_inclusive] from a named counter."""
    if upper_inclusive < 0:
        raise ValueError("upper_inclusive must be non-negative")
    material = f"{ALGORITHM}|{seed}|{index}|{field_name}".encode("ascii")
    digest = hashlib.sha256(material).digest()
    return int.from_bytes(digest, "big") % (upper_inclusive + 1)


def _nonzero(seed: int, index: int, field_name: str, maximum: int) -> int:
    return 1 + _derive(seed, index, field_name, maximum - 1)


def build_event(event_type: int, index: int, seed: int) -> dict[str, int]:
    """Build a profile-valid event object, not a stateful book transition."""
    if type(event_type) is not int:
        raise TypeError("event_type must be an integer (Boolean is not accepted)")
    if event_type not in OPERATION_NAMES:
        raise ValueError(f"unsupported event_type for generated corpus: {event_type}")
    if type(index) is not int:
        raise TypeError("index must be an integer (Boolean is not accepted)")
    if index < 0:
        raise ValueError("index must be non-negative")
    if type(seed) is not int:
        raise TypeError("seed must be an integer (Boolean is not accepted)")
    if seed < 0 or seed >= (1 << 64):
        raise ValueError("seed must be an unsigned 64-bit integer")

    # Deterministic disjoint ID ranges make every generated old ID unique.
    order_id = ((index + 1) << 32) | _nonzero(seed, index, "order_id_low", (1 << 32) - 1)
    new_order_id = 0
    side = 0
    price = 0
    quantity = 0

    if event_type == 1:  # ADD
        side = _derive(seed, index, "side", 1)
        price = _nonzero(seed, index, "price", (1 << 32) - 1)
        quantity = _nonzero(seed, index, "quantity", (1 << 32) - 1)
    elif event_type in (2, 3, 4):  # EXECUTE / EXECUTE_WITH_PRICE / CANCEL
        quantity = _nonzero(seed, index, "quantity", (1 << 32) - 1)
    elif event_type == 5:  # DELETE
        pass
    elif event_type == 6:  # REPLACE
        new_order_id = order_id ^ (1 << 63)
        price = _nonzero(seed, index, "price", (1 << 32) - 1)
        quantity = _nonzero(seed, index, "quantity", (1 << 32) - 1)

    # Source sequence gaps are legal after instrument filtering. Keep values
    # strictly increasing while deliberately not requiring contiguity.
    feed_sequence = 1000 + index * 3 + _derive(seed, index, "sequence_jitter", 2)
    exchange_timestamp = _derive(seed, index, "itch_timestamp", (1 << 48) - 1)
    session_id = _derive(seed, index, "session_id", (1 << 32) - 1)

    return {
        "event_type": event_type,
        "order_reference_number": order_id,
        "new_order_reference_number": new_order_id,
        "side": side,
        "price": price,
        "quantity": quantity,
        "execution_price": 0,
        "match_number": 0,
        "event_flags": 0,
        "feed_sequence_number": feed_sequence,
        "exchange_timestamp": exchange_timestamp,
        "internal_stream_session_id": session_id,
    }


def reference_pack(event: dict[str, int]) -> int:
    """Construct the logical payload independently of project implementation."""
    expected = {name for name, _width in FIELD_LAYOUT}
    if set(event) != expected:
        raise ValueError("event does not contain exactly the normalized-event fields")
    payload = 0
    for name, width in FIELD_LAYOUT:
        value = event[name]
        if type(value) is not int or not 0 <= value < (1 << width):
            raise ValueError(f"{name} is not an unsigned {width}-bit integer")
        payload = (payload << width) | value
    return payload


def reference_serialize(event: dict[str, int]) -> bytes:
    payload = reference_pack(event)
    return (payload << PADDING_BITS).to_bytes(SERIALIZED_LENGTH_BYTES, "big")


def build_dataset(seed: int = DEFAULT_SEED, per_operation: int = DEFAULT_PER_OPERATION) -> dict[str, Any]:
    if type(seed) is not int or seed < 0 or seed >= (1 << 64):
        raise ValueError("seed must be an unsigned 64-bit integer")
    if type(per_operation) is not int or not 1 <= per_operation <= 1000:
        raise ValueError("per_operation must be between 1 and 1000")

    vectors: list[dict[str, Any]] = []
    for event_type, operation in OPERATION_NAMES.items():
        for local_index in range(per_operation):
            global_index = (event_type - 1) * per_operation + local_index
            event = build_event(event_type, global_index, seed)
            image = reference_serialize(event)
            vectors.append({
                "test_id": f"M02-GEN-{operation}-{local_index + 1:03d}",
                "operation": operation,
                "input": event,
                "expected": {
                    "payload_width_bits": PAYLOAD_WIDTH_BITS,
                    "serialized_length_bytes": SERIALIZED_LENGTH_BYTES,
                    "serialized_hex": image.hex().upper(),
                    "padding_bits": PADDING_BITS,
                    "padding_value": 0,
                },
            })

    counts = {name: per_operation for name in OPERATION_NAMES.values()}
    return {
        "vector_set_id": VECTOR_SET_ID,
        "vector_version": VECTOR_VERSION,
        "generator": {
            "name": GENERATOR_NAME,
            "version": GENERATOR_VERSION,
            "source_sha256": _source_sha256(),
            "algorithm": ALGORITHM,
            "seed": seed,
            "per_operation": per_operation,
        },
        "contract": {
            "schema": "normalized_event_v1.schema.json",
            "payload_width_bits": PAYLOAD_WIDTH_BITS,
            "serialized_length_bytes": SERIALIZED_LENGTH_BYTES,
            "padding_bits": PADDING_BITS,
            "byte_order": "big-endian",
            "field_order": [name for name, _width in FIELD_LAYOUT],
            "supported_operations": OPERATION_NAMES,
            "reserved_zero_fields": ["execution_price", "match_number", "event_flags"],
        },
        "summary": {
            "vector_count": len(vectors),
            "operation_counts": counts,
        },
        "vectors": vectors,
    }


def canonical_json(dataset: dict[str, Any]) -> bytes:
    return (json.dumps(dataset, indent=2, sort_keys=True, ensure_ascii=True) + "\n").encode("utf-8")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write", action="store_true", help="write/replace the generated vector corpus")
    mode.add_argument("--check", action="store_true", help="verify the checked-in corpus is byte-for-byte reproducible")
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    parser.add_argument("--per-operation", type=int, default=DEFAULT_PER_OPERATION)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args(argv)

    output_path = args.output.expanduser().resolve()
    generated = canonical_json(build_dataset(args.seed, args.per_operation))
    if args.write:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_bytes(generated)
        print(f"Wrote deterministic vector corpus: {output_path}")
    else:
        if not output_path.is_file():
            print(f"ERROR: generated vector corpus is missing: {output_path}", file=sys.stderr)
            return 2
        existing = output_path.read_bytes()
        if existing != generated:
            print("ERROR: generated vector corpus differs from deterministic output", file=sys.stderr)
            print(f"Expected SHA-256: {hashlib.sha256(generated).hexdigest()}", file=sys.stderr)
            print(f"Actual SHA-256:   {hashlib.sha256(existing).hexdigest()}", file=sys.stderr)
            return 1
        print("Deterministic regeneration check: PASS (byte-for-byte identical)")

    dataset = build_dataset(args.seed, args.per_operation)
    print(f"Vector set: {VECTOR_SET_ID} v{VECTOR_VERSION}")
    print(f"Generator: {GENERATOR_NAME} v{GENERATOR_VERSION}")
    print(f"Generator source SHA-256: {_source_sha256()}")
    print(f"Seed: {args.seed}")
    print(f"Vectors: {len(dataset['vectors'])}")
    print(f"Operation counts: {dataset['summary']['operation_counts']}")
    print(f"Vector file SHA-256: {hashlib.sha256(generated).hexdigest()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
