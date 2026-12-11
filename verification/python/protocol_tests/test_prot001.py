#!/usr/bin/env python3
"""PROT-001: logical normalized-event field contract."""
from pathlib import Path
from common import load_vectors, event_contract_errors, serialize_with_project, require, main_guard

def run():
    cases = load_vectors("prot001")
    for path, vector in cases:
        event = vector["input"]
        errors = event_contract_errors(event)
        require(not errors, f"{vector['test_id']}: " + "; ".join(errors))
        image = serialize_with_project(event)
        require(len(image) == 59, f"{vector['test_id']}: expected 59 bytes, got {len(image)}")
        print(f"{vector['test_id']}: valid ({path.name})")
    return f"{len(cases)} valid normalized-event examples accepted and serialized"

if __name__ == "__main__":
    raise SystemExit(main_guard("PROT-001", run))
