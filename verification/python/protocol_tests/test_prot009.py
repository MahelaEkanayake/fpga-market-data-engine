#!/usr/bin/env python3
"""PROT-009: reject event codes outside the six-operation book profile."""
from common import load_vectors, event_contract_errors, serialize_with_project, require, main_guard


def run():
    cases = load_vectors("prot009")
    for path, vector in cases:
        errors = event_contract_errors(vector["input"])
        require(bool(errors), f"{vector['test_id']}: unsupported event code was accepted")
        require(any("unsupported normalized book event_type" in item for item in errors),
                f"{vector['test_id']}: reference rejection did not identify an unsupported event code")
        try:
            serialize_with_project(vector["input"])
        except ValueError as exc:
            require("unsupported normalized event_type" in str(exc),
                    f"{vector['test_id']}: production serializer reported the wrong error: {exc}")
        else:
            raise AssertionError(f"{vector['test_id']}: production serializer accepted unsupported event code")
        print(f"{vector['test_id']}: PASS — oracle and serializer rejected")
    return f"{len(cases)} unsupported/unknown event codes rejected"


if __name__ == "__main__":
    raise SystemExit(main_guard("PROT-009", run))
