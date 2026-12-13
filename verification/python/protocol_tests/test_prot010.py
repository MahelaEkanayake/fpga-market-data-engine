#!/usr/bin/env python3
"""PROT-010: reserved-zero fields, timestamp range and exact object shape."""
from common import load_vectors, event_contract_errors, serialize_with_project, require, main_guard


def run():
    cases = load_vectors("prot010")
    for path, vector in cases:
        errors = event_contract_errors(vector["input"])
        require(bool(errors), f"{vector['test_id']}: malformed reserved/timestamp field accepted")
        require(any(vector["expected_error_fragment"] in item for item in errors),
                f"{vector['test_id']}: reference oracle did not report expected error; got {errors}")
        try:
            serialize_with_project(vector["input"])
        except ValueError as exc:
            require(vector["expected_error_fragment"] in str(exc),
                    f"{vector['test_id']}: production serializer reported the wrong error: {exc}")
        else:
            raise AssertionError(f"{vector['test_id']}: production serializer accepted malformed profile fields")
        print(f"{vector['test_id']}: PASS — oracle and serializer rejected")
    return f"{len(cases)} reserved-field/timestamp/object-shape cases rejected"


if __name__ == "__main__":
    raise SystemExit(main_guard("PROT-010", run))
