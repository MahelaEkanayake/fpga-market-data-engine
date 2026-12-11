#!/usr/bin/env python3
"""Run PROT-001..PROT-008, preserve logs, and refresh the M0 verification report.

Run from any working directory:
    python3 scripts/protocol_tests/run_all_prot_tests.py

By default the script expects the project layout:
    scripts/protocol_tests/test_prot001.py ... test_prot008.py
    test_vectors/protocol_test_vectors/prot001/ ... prot008/
    software/python/event_serializer.py

The report is updated only from this run's captured output. A missing test,
missing serializer, or failed test is recorded as BLOCKED/FAIL, never PASS.
"""
from __future__ import annotations

import argparse
import hashlib
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
DEFAULT_REPORT = REPO_ROOT / "verification" / "reports" / "m0_serializer_verification.md"
DEFAULT_EVIDENCE_DIR = REPO_ROOT / "verification" / "reports" / "evidence"
TESTS = [f"test_prot{i:03d}.py" for i in range(1, 9)]
TEST_ID_RE = re.compile(r"^(PROT-\d{3}):\s+(PASS|FAIL)\b", re.MULTILINE)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def run_test(test_path: Path) -> dict:
    if not test_path.is_file():
        return {
            "name": test_path.name, "status": "BLOCKED", "returncode": None,
            "stdout": "", "stderr": f"Missing test script: {test_path}",
        }

    completed = subprocess.run(
        [sys.executable, str(test_path)],
        cwd=REPO_ROOT,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )
    status = "PASS" if completed.returncode == 0 else "FAIL"
    return {
        "name": test_path.name, "status": status,
        "returncode": completed.returncode,
        "stdout": completed.stdout, "stderr": completed.stderr,
    }


def render_report_section(results: list[dict], log_path: Path, log_hash: str,
                          run_time: str) -> str:
    passed = sum(item["status"] == "PASS" for item in results)
    failed = sum(item["status"] == "FAIL" for item in results)
    blocked = sum(item["status"] == "BLOCKED" for item in results)

    lines = [
        "## 5. PROT-001 to PROT-008 Protocol Regression",
        "",
        "### 5.1 Test Objective",
        "",
        "This regression runs the eight protocol test scripts against the Python "
        "reference checks and the repository event serializer where required. "
        "These Python checks do not, by themselves, prove RTL, AXI timing, DMA, "
        "or board-level behaviour.",
        "",
        "### 5.2 Test Cases and Execution Results",
        "",
        "| Test ID | Test objective | Runner result |",
        "|---|---|---|",
    ]
    descriptions = [
        "Logical normalized-event field contract",
        "Canonical 59-byte serializer",
        "Canonical padding and reserved event flags",
        "256-bit AXI4-Stream byte-lane mapping",
        "64-byte DDR staging-slot reference checks",
        "DMA batch framing and per-event TLAST reference checks",
        "AXI stream backpressure reference model",
        "Internal stream-session validation reference check",
    ]
    for index, description in enumerate(descriptions, start=1):
        result = results[index - 1]
        lines.append(f"| PROT-{index:03d} | {description} | **{result['status']}** |")

    lines += [
        "",
        "### 5.3 Run Summary",
        "",
        "| Metric | Observed result |",
        "|---|---:|",
        f"| Test scripts | {len(results)} |",
        f"| Passed | {passed} |",
        f"| Failed | {failed} |",
        f"| Blocked | {blocked} |",
        "",
        f"Run timestamp (UTC): `{run_time}`",
        "",
        f"Overall result: **{'PASSED' if passed == len(results) else 'FAILED' if failed else 'BLOCKED'}**",
        "",
        "### 5.4 Evidence",
        "",
        f"Combined execution log: `{log_path.as_posix()}`",
        "",
        f"SHA-256: `{log_hash}`",
        "",
        "The combined log contains each script's standard output, standard error, "
        "and exit status. Vector-level messages are retained there for traceability.",
        "",
        "### 5.5 Verification Limitations",
        "",
        "- PROT-007 checks a Python reference handshake model; it does not prove an RTL source holds AXI signals stable during a real stall.",
        "- PROT-008 checks the declared session-ID reference rule; it does not prove a hardware receiver rejects stale events.",
        "- PROT-003 and PROT-005 mutation checks exercise Python reference checkers, not the eventual RTL receiver/adapter.",
        "- PROT-004 and PROT-006 check generated reference beat/framing metadata, not a physical AXI DMA transfer.",
        "",
    ]
    return "\n".join(lines)


def update_report(report_path: Path, section: str) -> None:
    report_path.parent.mkdir(parents=True, exist_ok=True)
    existing = report_path.read_text(encoding="utf-8") if report_path.exists() else (
        "# M0 — Serializer and Input Validation Verification Report\n\n"
        "**Document:** `m0_serializer_verification.md`  \n"
        "**Status:** Generated from recorded test executions\n\n"
    )

    # Replace the previous automatically generated PROT section, if present.
    marker = "## 5. PROT-001 to PROT-008 Protocol Regression"
    if marker in existing:
        existing = existing.split(marker, 1)[0].rstrip() + "\n\n"
    else:
        existing = existing.rstrip() + "\n\n"
    report_path.write_text(existing + section, encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Run all PROT tests, save evidence logs, and update the M0 report."
    )
    parser.add_argument("--report", type=Path, default=DEFAULT_REPORT,
                        help=f"Report path (default: {DEFAULT_REPORT})")
    parser.add_argument("--evidence-dir", type=Path, default=DEFAULT_EVIDENCE_DIR,
                        help=f"Evidence directory (default: {DEFAULT_EVIDENCE_DIR})")
    args = parser.parse_args()

    report_path = args.report.expanduser().resolve()
    evidence_dir = args.evidence_dir.expanduser().resolve()
    evidence_dir.mkdir(parents=True, exist_ok=True)
    log_path = evidence_dir / "protocol_tests.log"

    run_time = datetime.now(timezone.utc).replace(microsecond=0).isoformat()
    results = []

    for test_name in TESTS:
        result = run_test(HERE / test_name)
        results.append(result)

    log_lines = [
        "M0 PROTOCOL TEST REGRESSION",
        f"Run timestamp (UTC): {run_time}",
        f"Repository root: {REPO_ROOT}",
        f"Python executable: {sys.executable}",
        f"Python version: {sys.version.split()[0]}",
        "=" * 72,
    ]
    for result in results:
        log_lines += [
            "",
            f"### {result['name']} — {result['status']}",
            f"Exit code: {result['returncode']}",
            "--- STDOUT ---",
            result["stdout"].rstrip() or "(no standard output)",
            "--- STDERR ---",
            result["stderr"].rstrip() or "(no standard error)",
        ]
    log_lines += ["", "=" * 72]
    passed = sum(r["status"] == "PASS" for r in results)
    failed = sum(r["status"] == "FAIL" for r in results)
    blocked = sum(r["status"] == "BLOCKED" for r in results)
    log_lines.append(
        f"SUMMARY: {passed} passed, {failed} failed, {blocked} blocked, {len(results)} total"
    )
    log_lines.append(
        "PROTOCOL SUITE: " +
        ("PASSED" if passed == len(results) else "FAILED" if failed else "BLOCKED")
    )
    log_path.write_text("\n".join(log_lines) + "\n", encoding="utf-8")
    log_hash = sha256_file(log_path)

    section = render_report_section(
        results, log_path.relative_to(REPO_ROOT) if log_path.is_relative_to(REPO_ROOT) else log_path,
        log_hash, run_time
    )
    update_report(report_path, section)

    for result in results:
        print(f"{result['name']}: {result['status']}")
    print("-" * 68)
    print(f"Summary: {passed} passed, {failed} failed, {blocked} blocked, {len(results)} total")
    print(f"Log: {log_path}")
    print(f"SHA-256: {log_hash}")
    print(f"Updated report: {report_path}")

    if failed:
        print("PROTOCOL SUITE: FAILED")
        return 1
    if blocked:
        print("PROTOCOL SUITE: BLOCKED")
        return 2
    print("PROTOCOL SUITE: PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
