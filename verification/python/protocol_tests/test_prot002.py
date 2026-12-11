#!/usr/bin/env python3
"""PROT-002: canonical 59-byte MSB-first serializer."""
from common import load_vectors, serialize_with_project, require, main_guard

def run():
    cases = load_vectors("prot002")
    for path, vector in cases:
        expected = bytes.fromhex(vector["expected"]["serialized_hex"])
        actual = serialize_with_project(vector["input"])
        require(len(expected) == vector["expected"]["serialized_length_bytes"],
                f"{vector['test_id']}: golden output length field is inconsistent")
        require(len(actual) == 59, f"{vector['test_id']}: serializer returned {len(actual)} bytes")
        require(actual == expected, f"{vector['test_id']}: byte-for-byte mismatch")
        print(f"{vector['test_id']}: PASS (59 bytes)")
    return f"{len(cases)} canonical serialization golden vectors matched byte-for-byte"

if __name__ == "__main__":
    raise SystemExit(main_guard("PROT-002", run))
