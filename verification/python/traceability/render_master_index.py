#!/usr/bin/env python3
"""Render the human-readable verification ID index from authoritative JSON catalogues."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
DOC_PATH = REPO_ROOT / "docs/verification/verification_id_master_index.md"
MASTER_PATH = REPO_ROOT / "verification/traceability/verification_id_master_index_v1.json"


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def rel_link(repo_path: str, label: str | None = None) -> str:
    target = f"../../{repo_path}"
    display = label or repo_path
    return f"[{display}]({target})"


def format_refs(refs: list[dict], empty: str = "—") -> str:
    if not refs:
        return empty
    rendered = []
    for ref in refs:
        path = ref["path"]
        kind = ref.get("kind", "file")
        display = path
        if kind == "directory" and "expected_count" in ref:
            display += f" ({ref['expected_count']} JSON files)"
        elif kind == "glob" and "expected_count" in ref:
            display += f" ({ref['expected_count']} matches)"
        if ref.get("selectors"):
            display += ": " + ", ".join(ref["selectors"])
        if kind in {"file", "directory", "catalogue_entries"}:
            rendered.append(rel_link(path, display))
        else:
            rendered.append(f"`{display}`")
    return "<br>".join(rendered)


def format_tests(tests: list[dict]) -> str:
    parts = []
    for test in tests:
        path = test["path"]
        filename = Path(path).name
        kind = test.get("kind", "file")
        if kind == "unittest":
            label = f"{filename} · `{test['method']}`"
        elif kind == "script":
            label = f"{filename}"
        else:
            label = filename
        parts.append(rel_link(path, label))
    return "<br>".join(parts) if parts else "—"


def format_implementations(paths: list[str]) -> str:
    return "<br>".join(rel_link(path, Path(path).name) for path in paths) or "—"


def format_suites(suites: list[str]) -> str:
    return ", ".join(f"`{suite}`" for suite in suites) or "—"


def render_index() -> str:
    master = load_json(MASTER_PATH)
    catalogues = {}
    for item in master["catalogues"]:
        catalogues[item["namespace"]] = load_json(REPO_ROOT / item["catalogue"])

    lines = [
        "# Verification ID Master Index",
        "",
        "**Purpose:** Single navigation and traceability entry point for PROT, INV and REF identifiers. The versioned JSON catalogues are authoritative; this page is rendered from them so the human-readable index cannot silently drift.",
        "",
        "## Start here",
        "",
        "| Namespace | Range | Entries | Machine-readable catalogue | Schema / execution |",
        "|---|---:|---:|---|---|",
    ]
    index_rows = [
        ("PROT", "PROT-001–PROT-013", "13", "protocol_requirements_v1.json", "PROT-013 manifest and PROT suite"),
        ("INV", "INV-001–INV-020", "20", "invariant_cases_v1.json", "20 JSON-defined corruption cases executed by TRACE"),
        ("REF", "REF-001–REF-015", "15", "reference_requirements_v1.json", "Unit tests, SEM/RND vectors and evidence"),
    ]
    for namespace, span, count, filename, execution in index_rows:
        item = next(entry for entry in master["catalogues"] if entry["namespace"] == namespace)
        schema_link = rel_link(item["schema"], "catalogue schema")
        lines.append(
            f"| {namespace} | {span} | {count} | {rel_link(item['catalogue'], filename)} | {schema_link}; {execution} |"
        )
    lines += [
        "",
        f"**Master JSON index:** {rel_link('verification/traceability/verification_id_master_index_v1.json')}",
        f"**TRACE runner:** {rel_link(master['trace_runner'])}",
        f"**PROT-013 fixture manifest:** {rel_link(master['prot013_manifest'])}",
        "",
        "**Run TRACE:** `python3 verification/python/traceability/run_traceability.py`",
        "**Run the unified regression:** `python3 verification/python/run_m0_regression.py --timeout 180`",
        "",
        "These are requirement/catalogue JSON files, not 48 separate event-vector files. PROT entries point to the existing protocol fixtures; the INV catalogue embeds 20 restricted JSON corruption scenarios; REF entries point to directed Python tests and the shared SEM/RND event corpora. A separate event vector is not required when a requirement is directly and adequately expressed by a unit-test setup (for example, an empty-book construction check).",
        "",
        "Each catalogue distinguishes host-side Python verification from hardware verification. A Python `PASS` does not imply RTL, DMA or board-level acceptance.",
        "",
        "## 1. PROT-001 through PROT-013",
        "",
        "| ID | Objective | Requirement | Implementation | Executable test | JSON vectors / evidence | Python status | Hardware status |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for entry in catalogues["PROT"]["entries"]:
        evidence = format_refs([{"path": p, "kind": "file"} for p in entry["evidence_files"]])
        vectors = format_refs(entry["vector_references"])
        lines.append(
            f"| `{entry['id']}` | {entry['title']} | {entry['requirement']} | "
            f"{format_implementations(entry['implementation_files'])} | {format_tests(entry['tests'])} | "
            f"{vectors}<br>{evidence} | {entry['python_status']} | {entry['hardware_status']} |"
        )

    lines += [
        "",
        "## 2. INV-001 through INV-020",
        "",
        "Each invariant has a machine-readable corruption case. The TRACE runner applies only an explicit allowlisted mutation operation; JSON never contains Python code. The runner requires the observed violation-code set to match the catalogue exactly. A single corruption may expose secondary structural violations, which are listed explicitly in `expected_violation_codes`.",
        "",
        "| ID | Invariant | Requirement | Implementation | JSON corruption operation | Existing directed test | Expected violation codes | Python status | Hardware status |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for entry in catalogues["INV"]["entries"]:
        mutation = entry["mutation"]["operation"]
        expected = ", ".join(f"`{value}`" for value in entry["expected_violation_codes"])
        lines.append(
            f"| `{entry['id']}` | {entry['title']} | {entry['requirement']} | "
            f"{format_implementations(entry['implementation_files'])} | `{mutation}` | "
            f"{format_tests(entry['tests'])} | {expected} | {entry['python_status']} | {entry['hardware_status']} |"
        )

    lines += [
        "",
        "## 3. REF-001 through REF-015",
        "",
        "REF identifiers are requirement-level identifiers, not one-script-per-ID names. Each row maps the requirement to its concrete test methods, implementation files and versioned SEM/RND JSON vectors. A row with no standalone vector explicitly relies on directed unit-test coverage; it is not a missing artefact by default.",
        "",
        "| ID | Requirement | Requirement detail | Implementation | Executable test methods / runners | JSON event vectors | JSON case catalogues / coverage | Suites | Python status | Hardware status |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]
    for entry in catalogues["REF"]["entries"]:
        vectors = format_refs(entry["vector_references"], empty="—")
        case_catalogues = format_refs(entry.get("case_catalogue_references", []), empty="—")
        if case_catalogues == "—":
            case_catalogues = entry.get("json_case_coverage", "Directed Python unit tests; no standalone event JSON required")
        else:
            case_catalogues += "<br>" + entry.get("json_case_coverage", "JSON case catalogue")
        if vectors == "—" and case_catalogues == "—":
            vectors = "Directed Python unit tests; no standalone event JSON required"
        lines.append(
            f"| `{entry['id']}` | {entry['title']} | {entry['requirement']} | "
            f"{format_implementations(entry['implementation_files'])} | {format_tests(entry['tests'])} | "
            f"{vectors} | {case_catalogues} | {format_suites(entry['suite_ids'])} | "
            f"{entry['python_status']} | {entry['hardware_status']} |"
        )

    lines += [
        "",
        "## 4. Validation and evidence rules",
        "",
        f"- Catalogue schema: {rel_link('verification/schemas/traceability_catalog_v1.schema.json')}",
        f"- Master-index schema: {rel_link('verification/schemas/verification_id_master_index_v1.schema.json')}",
        f"- PROT-013 manifest schema: {rel_link('verification/schemas/prot013_schema_regression_manifest_v1.schema.json')}",
        f"- Automated checker: {rel_link(master['trace_runner'])}",
        "- TRACE validates the exact ID inventories (13 PROT, 20 INV, 15 REF), schemas, every referenced implementation/test/vector/case-catalogue/evidence path, referenced unittest method names, the PROT-013 fixture inventory, and all 20 JSON-defined invariant corruption cases.",
        "- PROT continues to execute PROT-001..PROT-013; REF, SEM and RND continue to execute their own model/vector suites. TRACE checks traceability and does not replace those suites.",
        "- Host-side status and hardware status are separate. Hardware status remains pending where RTL/PL/AXI/DMA behaviour has not been implemented and verified.",
        "",
        "## 5. Quick lookup commands",
        "",
        "```bash",
        "# Search for a requirement in the machine-readable catalogue",
        "rg -n 'REF-015' verification/traceability docs/verification",
        "",
        "# Run only traceability checks",
        "python3 verification/python/run_m0_regression.py --only TRACE",
        "",
        "# Verify that this Markdown page matches the JSON catalogues",
        "python3 verification/python/traceability/render_master_index.py --check",
        "",
        "# Run all active suites",
        "python3 verification/python/run_m0_regression.py --timeout 180",
        "```",
        "",
    ]
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--write", action="store_true", help="write the rendered Markdown index")
    action.add_argument("--check", action="store_true", help="check the Markdown index without modifying it")
    args = parser.parse_args()
    expected = render_index()
    if args.write:
        DOC_PATH.write_text(expected, encoding="utf-8")
        print(f"WROTE: {DOC_PATH.relative_to(REPO_ROOT)}")
        return 0
    if not DOC_PATH.is_file() or DOC_PATH.read_text(encoding="utf-8") != expected:
        print("TRACE INDEX: FAIL — Markdown index differs from the authoritative JSON catalogues")
        print("Run: python3 verification/python/traceability/render_master_index.py --write")
        return 1
    print("TRACE INDEX: PASS — Markdown index matches all machine-readable catalogues")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
