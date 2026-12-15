#!/usr/bin/env python3
"""Validate M0 verification-ID catalogues and execute declarative INV cases.

The TRACE suite checks that every PROT/INV/REF identifier is represented in
its machine-readable catalogue, all referenced paths/methods/vectors/evidence
exist, and each INV case applies a restricted corruption operation that the
order-book invariant checker must detect. JSON never contains executable code.
"""
from __future__ import annotations

import ast
import json
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[3]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

try:
    from jsonschema import Draft202012Validator
except ImportError as exc:  # pragma: no cover - environment-specific
    raise SystemExit("TRACE requires jsonschema; install requirements-dev.txt") from exc

from software.reference_engine import NormalizedEvent, Order, OrderBook, Side
from software.reference_engine.model import _PriceLevel
from verification.python.traceability.render_master_index import render_index

MASTER_PATH = REPO_ROOT / "verification/traceability/verification_id_master_index_v1.json"
MASTER_SCHEMA_PATH = REPO_ROOT / "verification/schemas/verification_id_master_index_v1.schema.json"
CATALOG_SCHEMA_PATH = REPO_ROOT / "verification/schemas/traceability_catalog_v1.schema.json"
EXPECTED_IDS = {
    "PROT": [f"PROT-{index:03d}" for index in range(1, 14)],
    "INV": [f"INV-{index:03d}" for index in range(1, 21)],
    "REF": [f"REF-{index:03d}" for index in range(1, 16)],
}
ALLOWED_MUTATIONS = {
    "inject_order_into_existing_level",
    "inject_order_and_new_price_level",
    "replace_order_record",
    "move_order_and_fifo_reference_to_id",
    "replace_price_level_key",
    "add_malformed_price_level_key",
    "add_invalid_price_level_key",
    "clear_fifo_queue",
    "duplicate_fifo_reference",
    "append_inactive_fifo_reference",
    "add_duplicate_membership_level",
    "clear_all_price_levels",
    "override_best_price_method",
    "replace_order_with_malformed_object",
    "replace_fifo_queue_with_tuple",
}


class TraceabilityFailure(RuntimeError):
    pass


def read_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise TraceabilityFailure(f"cannot read JSON {path.relative_to(REPO_ROOT)}: {exc}") from exc


def require(condition: bool, message: str) -> None:
    if not condition:
        raise TraceabilityFailure(message)


def validate_document(document: Any, schema_path: Path, label: str) -> None:
    schema = read_json(schema_path)
    Draft202012Validator.check_schema(schema)
    validator = Draft202012Validator(schema)
    errors = sorted(validator.iter_errors(document), key=lambda error: (list(error.absolute_path), error.message))
    if errors:
        rendered = "; ".join(
            f"{list(error.absolute_path)}: {error.message}" for error in errors[:5]
        )
        raise TraceabilityFailure(f"{label} fails {schema_path.relative_to(REPO_ROOT)}: {rendered}")


def python_methods(path: Path) -> set[str]:
    try:
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    except (OSError, SyntaxError) as exc:
        raise TraceabilityFailure(f"cannot parse Python test file {path.relative_to(REPO_ROOT)}: {exc}") from exc
    return {
        node.name for node in ast.walk(tree)
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
    }


def validate_reference(ref: dict[str, Any], label: str) -> None:
    rel = ref["path"]
    path = REPO_ROOT / rel
    require(path.exists(), f"{label}: referenced path does not exist: {rel}")
    kind = ref.get("kind", "file")
    if kind == "unittest":
        method = ref.get("method")
        require(bool(method), f"{label}: unittest reference has no method: {rel}")
        require(method in python_methods(path), f"{label}: method {method!r} not found in {rel}")
    elif kind == "script":
        identifier = ref.get("identifier")
        source = path.read_text(encoding="utf-8")
        if identifier:
            require(identifier in source, f"{label}: script {rel} does not identify {identifier}")
    elif kind in {"runner", "implementation"}:
        require(path.is_file(), f"{label}: expected file reference: {rel}")
    else:
        raise TraceabilityFailure(f"{label}: unsupported reference kind {kind!r}")


def validate_vector_reference(ref: dict[str, Any], label: str) -> None:
    rel = ref["path"]
    kind = ref.get("kind", "file")
    path = REPO_ROOT / rel
    if kind == "file":
        require(path.is_file(), f"{label}: missing vector file {rel}")
        count = 1
    elif kind == "directory":
        require(path.is_dir(), f"{label}: missing vector directory {rel}")
        count = len(list(path.glob("*.json")))
    elif kind == "glob":
        matches = sorted(REPO_ROOT.glob(rel))
        count = len(matches)
        require(count > 0, f"{label}: vector glob matched no files: {rel}")
        require(all(match.is_file() for match in matches), f"{label}: glob contains a non-file: {rel}")
    else:
        raise TraceabilityFailure(f"{label}: unsupported vector reference kind {kind!r}")

    if "expected_count" in ref:
        require(count == ref["expected_count"],
                f"{label}: expected {ref['expected_count']} vectors at {rel}, found {count}")

    selectors = ref.get("selectors")
    if selectors:
        document = read_json(path)
        if "vectors" in document:
            present = {item.get("vector_id") for item in document["vectors"]}
        elif "corpus" in document and "vectors" in document["corpus"]:
            present = {item.get("vector_id") for item in document["corpus"]["vectors"]}
        else:
            raise TraceabilityFailure(f"{label}: cannot resolve selectors in {rel}")
        missing = sorted(set(selectors) - present)
        require(not missing, f"{label}: selectors absent from {rel}: {missing}")


def validate_case_catalogue_reference(ref: dict[str, Any], label: str) -> None:
    rel = ref["path"]
    path = REPO_ROOT / rel
    require(path.is_file(), f"{label}: missing JSON case catalogue {rel}")
    document = read_json(path)
    validate_document(document, CATALOG_SCHEMA_PATH, f"{label} case catalogue")
    require(document.get("catalog_type") == "invariant_cases",
            f"{label}: expected an invariant_cases catalogue at {rel}")
    selectors = set(ref.get("selectors", []))
    present = {item.get("id") for item in document.get("entries", [])}
    require(bool(selectors), f"{label}: case-catalogue reference has no selectors")
    missing = sorted(selectors - present)
    require(not missing, f"{label}: case-catalogue selectors absent from {rel}: {missing}")


def create_seeded_book(entry: dict[str, Any]) -> OrderBook:
    setup = entry.get("setup", {})
    seed = entry.get("seed_order", {"order_id": 1, "side": 0, "price": 2500, "quantity": 10})
    book = OrderBook(
        max_orders=setup.get("max_orders", 1024),
        max_price_levels=setup.get("max_price_levels", 1024),
    )
    event = NormalizedEvent(
        event_type=1,
        order_id=seed["order_id"],
        new_order_id=0,
        side=seed["side"],
        price=seed["price"],
        quantity=seed["quantity"],
        execution_price=0,
        match_number=0,
        event_flags=0,
        feed_sequence_number=1,
        exchange_timestamp=100,
        session_id=7,
    )
    result = book.apply_event(event)
    require(result.accepted, f"{entry['id']}: failed to construct valid seed book: {result}")
    return book


def apply_named_mutation(book: OrderBook, mutation: dict[str, Any]) -> None:
    operation = mutation["operation"]
    args = mutation.get("arguments", {})
    require(operation in ALLOWED_MUTATIONS, f"unsupported mutation operation {operation!r}")

    if operation == "inject_order_into_existing_level":
        order_id = args["order_id"]
        order = Order(order_id, Side.BUY, 2500, args["quantity"])
        book._orders[order_id] = order
        book._price_levels[(Side.BUY, 2500)].order_ids.append(order_id)
    elif operation == "inject_order_and_new_price_level":
        order_id, side, price, quantity = args["order_id"], Side(args["side"]), args["price"], args["quantity"]
        book._orders[order_id] = Order(order_id, side, price, quantity)
        book._price_levels[(side, price)] = _PriceLevel([order_id])
    elif operation == "replace_order_record":
        record = args["record"]
        book._orders[args["order_id"]] = Order(
            record["order_id"], record["side"], record["price"], record["remaining_quantity"]
        )
    elif operation == "move_order_and_fifo_reference_to_id":
        old_id, new_id = args["old_order_id"], args["new_order_id"]
        old = book._orders.pop(old_id)
        book._orders[new_id] = Order(new_id, old.side, old.price, old.remaining_quantity)
        for level in book._price_levels.values():
            level.order_ids[:] = [new_id if value == old_id else value for value in level.order_ids]
    elif operation == "replace_price_level_key":
        old_key = next(iter(book._price_levels))
        level = book._price_levels.pop(old_key)
        new_key = args["new_key"]
        if isinstance(new_key, list):
            side_value, price_value = new_key
            if isinstance(side_value, int) and not isinstance(side_value, bool) and side_value in (0, 1):
                side_value = Side(side_value)
            new_key = (side_value, price_value)
        book._price_levels[new_key] = level
    elif operation == "add_malformed_price_level_key":
        book._price_levels[args["new_key"]] = _PriceLevel([1])
    elif operation == "add_invalid_price_level_key":
        new_key = args["new_key"]
        require(isinstance(new_key, list) and len(new_key) == 2,
                "add_invalid_price_level_key requires a two-value list key")
        book._price_levels[tuple(new_key)] = _PriceLevel([1])
    elif operation == "clear_fifo_queue":
        next(iter(book._price_levels.values())).order_ids.clear()
    elif operation == "duplicate_fifo_reference":
        level = next(iter(book._price_levels.values()))
        level.order_ids.append(level.order_ids[0])
    elif operation == "append_inactive_fifo_reference":
        next(iter(book._price_levels.values())).order_ids.append(args["order_id"])
    elif operation == "add_duplicate_membership_level":
        side, price = Side(args["side"]), args["price"]
        book._price_levels[(side, price)] = _PriceLevel([1])
    elif operation == "clear_all_price_levels":
        book._price_levels.clear()
    elif operation == "override_best_price_method":
        method, value = args["method"], args["value"]
        require(method in {"get_best_bid", "get_best_ask"}, f"invalid best-price method {method!r}")
        setattr(book, method, lambda: value)
    elif operation == "replace_order_with_malformed_object":
        book._orders[1] = object()
    elif operation == "replace_fifo_queue_with_tuple":
        level = next(iter(book._price_levels.values()))
        level.order_ids = tuple(level.order_ids)
    else:  # pragma: no cover - the allowlist makes this defensive
        raise TraceabilityFailure(f"unimplemented mutation operation {operation}")


def execute_invariant_cases(entries: list[dict[str, Any]]) -> int:
    passed = 0
    for entry in entries:
        book = create_seeded_book(entry)
        apply_named_mutation(book, entry["mutation"])
        violations = book.check_invariants()
        observed = {message.split(" ", 1)[0] for message in violations}
        expected = set(entry["expected_violation_codes"])
        missing = sorted(expected - observed)
        unexpected = sorted(observed - expected)
        require(not missing and not unexpected,
                f"{entry['id']}: expected exactly {sorted(expected)}; "
                f"missing={missing}, unexpected={unexpected}; details={violations}")
        passed += 1
        print(f"{entry['id']}: PASS (expected {', '.join(sorted(expected))})")
    return passed


def main() -> int:
    try:
        master = read_json(MASTER_PATH)
        validate_document(master, MASTER_SCHEMA_PATH, "master index")
        markdown_index = REPO_ROOT / "docs/verification/verification_id_master_index.md"
        require(markdown_index.is_file(), "human-readable verification ID master index is missing")
        require(markdown_index.read_text(encoding="utf-8") == render_index(),
                "human-readable verification ID master index is stale; regenerate it with "
                "verification/python/traceability/render_master_index.py --write")
        catalog_schema_doc = read_json(CATALOG_SCHEMA_PATH)
        Draft202012Validator.check_schema(catalog_schema_doc)

        registry_path = REPO_ROOT / "verification/suite_registry.json"
        registry = read_json(registry_path)
        registered_suite_ids = {suite["id"] for suite in registry.get("suites", [])}
        require("TRACE" in registered_suite_ids, "TRACE suite is not registered in suite_registry.json")
        require(master["trace_runner"] == "verification/python/traceability/run_traceability.py",
                "master index points at a different TRACE runner")

        catalogue_docs: dict[str, dict[str, Any]] = {}
        expected_catalogues = {item["namespace"]: item for item in master["catalogues"]}
        for namespace, expected_ids in EXPECTED_IDS.items():
            index_entry = expected_catalogues.get(namespace)
            require(index_entry is not None, f"master index lacks namespace {namespace}")
            cat_path = REPO_ROOT / index_entry["catalogue"]
            doc = read_json(cat_path)
            validate_document(doc, CATALOG_SCHEMA_PATH, f"{namespace} catalogue")
            require(doc["catalog_type"] == {
                "PROT":"protocol_requirements", "INV":"invariant_cases", "REF":"reference_requirements"
            }[namespace], f"{namespace} catalogue_type mismatch")
            ids = [entry["id"] for entry in doc["entries"]]
            require(ids == expected_ids, f"{namespace} catalogue ID inventory/order mismatch: {ids}")
            require(index_entry["entry_count"] == len(expected_ids), f"{namespace} master-index entry count mismatch")
            require(index_entry["first_id"] == expected_ids[0] and index_entry["last_id"] == expected_ids[-1],
                    f"{namespace} master-index ID range mismatch")
            require(index_entry["schema"] == "verification/schemas/traceability_catalog_v1.schema.json",
                    f"{namespace} points to an unexpected catalogue schema")
            catalogue_docs[namespace] = doc

        checked_paths = 0
        for namespace, doc in catalogue_docs.items():
            for entry in doc["entries"]:
                label = entry["id"]
                for rel in entry["implementation_files"]:
                    require((REPO_ROOT / rel).is_file(), f"{label}: implementation file missing: {rel}")
                    checked_paths += 1
                for ref in entry["tests"]:
                    validate_reference(ref, label)
                    checked_paths += 1
                for ref in entry["vector_references"]:
                    validate_vector_reference(ref, label)
                    checked_paths += 1
                for ref in entry.get("case_catalogue_references", []):
                    validate_case_catalogue_reference(ref, label)
                    checked_paths += 1
                for rel in entry["evidence_files"]:
                    evidence_path = REPO_ROOT / rel
                    if rel == "verification/reports/evidence/traceability.log":
                        # TRACE's own log is captured by the unified parent only
                        # after this process exits. Validate the declared output
                        # location, not a file that cannot exist yet at run time.
                        require(evidence_path.parent.is_dir(),
                                f"{label}: TRACE evidence output directory is missing: {evidence_path.parent}")
                    else:
                        require(evidence_path.is_file(), f"{label}: evidence file missing: {rel}")
                    checked_paths += 1
                unknown_suites = set(entry["suite_ids"]) - registered_suite_ids
                require(not unknown_suites, f"{label}: unregistered suite ID(s): {sorted(unknown_suites)}")

        # Validate the PROT-013 manifest contract and its declared fixture inventory.
        manifest_path = REPO_ROOT / master["prot013_manifest"]
        manifest = read_json(manifest_path)
        manifest_schema_path = REPO_ROOT / "verification/schemas/prot013_schema_regression_manifest_v1.schema.json"
        validate_document(manifest, manifest_schema_path, "PROT-013 manifest")
        prot_fixtures = list(REPO_ROOT.glob(manifest["protocol_fixture_glob"]))
        nt_fixtures = list(REPO_ROOT.glob(manifest["negative_fixture_glob"]))
        require(len(prot_fixtures) == manifest["expected_protocol_fixture_count"],
                f"PROT-013 manifest expected {manifest['expected_protocol_fixture_count']} protocol fixtures, found {len(prot_fixtures)}")
        require(len(nt_fixtures) == len(manifest["expected_negative_fixture_ids"]),
                "PROT-013 manifest negative fixture count does not match its ID inventory")
        for path in nt_fixtures:
            require(path.is_file(), f"PROT-013 glob returned non-file {path}")

        # Each invariant row is a live JSON-defined corruption case.
        inv_count = execute_invariant_cases(catalogue_docs["INV"]["entries"])
        total = sum(len(doc["entries"]) for doc in catalogue_docs.values())
        print("\nTRACEABILITY SUMMARY")
        print(f"PROT requirements: {len(catalogue_docs['PROT']['entries'])}/13 mapped")
        print(f"INV corruption cases: {inv_count}/20 executed")
        print(f"REF requirements: {len(catalogue_docs['REF']['entries'])}/15 mapped")
        print(f"Master-index/catalogue references checked: {checked_paths}")
        print(f"PROT-013 fixture inventory: {len(prot_fixtures)} protocol JSON files; {len(nt_fixtures)} NT JSON files")
        print(f"Total identifiers indexed: {total}/48")
        print("TRACE: PASS")
        return 0
    except TraceabilityFailure as exc:
        print(f"TRACE: FAIL: {exc}", file=sys.stderr)
        return 1
    except Exception as exc:  # keep unexpected failures visible to unified runner
        print(f"TRACE: FAIL: unexpected {type(exc).__name__}: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
