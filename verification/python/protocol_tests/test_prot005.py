#!/usr/bin/env python3
"""PROT-005: proposed 64-byte DDR staging-slot adapter."""
from common import load_json, vector_dir, serialize_with_project, make_slot, check_staging_slot, require, main_guard

def run():
    path = vector_dir("prot005") / "prot005_staging_slots.json"
    vector = load_json(path)
    for slot_case in vector["slots"]:
        image = serialize_with_project(slot_case["input"])
        slot = make_slot(image)
        expected = bytes.fromhex(slot_case["expected_slot_hex"])
        require(len(slot) == 64, f"slot {slot_case['slot_index']}: not 64 bytes")
        require(slot == expected, f"slot {slot_case['slot_index']}: slot image mismatch")
        require(slot[59:] == bytes(5), f"slot {slot_case['slot_index']}: non-zero five-byte slot padding")

    # Negative mutation: a non-zero slot-padding byte must be rejected.
    corruption = vector["expected"]["corruption_case"]
    sample = make_slot(serialize_with_project(vector["slots"][corruption["slot_index"]]["input"]))
    corrupted = bytearray(sample)
    corrupted[corruption["byte_index"]] = int(corruption["value"], 16)

    rejected = False
    try:
        check_staging_slot(bytes(corrupted))
    except AssertionError:
        rejected = True
    require(rejected, "non-zero staging-slot padding was not rejected")

    return f"{len(vector['slots'])} staging slots matched; non-zero slot-padding mutation rejected"

if __name__ == "__main__":
    raise SystemExit(main_guard("PROT-005", run))
