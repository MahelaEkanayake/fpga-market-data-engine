#!/usr/bin/env python3
"""PROT-003: canonical padding bits."""
from common import load_json, vector_dir, serialize_with_project, check_canonical_image, event_contract_errors, require, main_guard

def run():
    path = vector_dir("prot003") / "prot003_padding_reserved.json"
    vector = load_json(path)
    event = vector["input"]
    actual = serialize_with_project(event)
    expected = bytes.fromhex(vector["expected"]["canonical_serialized_hex"])
    require(actual == expected, "canonical serializer output differs from the golden image")
    check_canonical_image(actual)

    # Negative pad-bit mutation: validate the corrupted image through the contract checker.
    pad_mutation = next(
        item for item in vector["expected"]["mutations"]
        if item["mutation_id"] == "PROT-003-NEG-PAD"
    )
    corrupted = bytearray(actual)
    if pad_mutation["operation"] != "OR":
        raise ValueError("unsupported pad mutation operation")
    corrupted[-1] |= int(pad_mutation["value"], 16)
    rejected = False
    try:
        check_canonical_image(bytes(corrupted))
    except AssertionError:
        rejected = True
    require(rejected, "non-zero canonical padding mutation was not rejected by the reference checker")

    # Event flags are checked as a whole reserved-zero field in PROT-010.

    return "canonical seven-bit padding verified; non-zero padding mutation rejected by the reference oracle (DUT receiver hook still required)"

if __name__ == "__main__":
    raise SystemExit(main_guard("PROT-003", run))
