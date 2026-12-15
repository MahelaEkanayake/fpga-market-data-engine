#!/usr/bin/env python3
"""Run PROT-001..PROT-013, preserve native evidence and refresh only its report block.

Run from any working directory:
    python3 verification/python/protocol_tests/run_all_prot_tests.py

This suite checks Python protocol/reference behaviour. It does not run RTL,
AXI DMA or board-level tests.
"""
from __future__ import annotations

import argparse
import hashlib
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
DEFAULT_REPORT = REPO_ROOT / "verification" / "reports" / "m0_serializer_verification.md"
DEFAULT_EVIDENCE_DIR = REPO_ROOT / "verification" / "reports" / "evidence"
TESTS = [f"test_prot{i:03d}.py" for i in range(1, 14)]
START_MARKER = "<!-- PROT_RUN_RESULTS_START -->"
END_MARKER = "<!-- PROT_RUN_RESULTS_END -->"


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def python_executable_label() -> str:
    """Describe the interpreter without committing a machine-specific path."""
    executable = Path(sys.executable)
    try:
        relative = executable.absolute().relative_to(REPO_ROOT.resolve())
    except ValueError:
        return f"system interpreter ({executable.name or 'python'})"
    return f"repository-local interpreter ({relative.as_posix()})"


def inherited_provenance() -> tuple[str, str, str]:
    """Use unified-runner provenance when present; otherwise report standalone state."""
    head = __import__("os").environ.get("M0_REGRESSION_GIT_HEAD", "")
    tree = __import__("os").environ.get("M0_REGRESSION_WORKTREE", "")
    source_hash = __import__("os").environ.get("M0_REGRESSION_SOURCE_HASH", "")
    if not head:
        probe = subprocess.run(["git", "rev-parse", "HEAD"], cwd=REPO_ROOT,
                               text=True, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        head = probe.stdout.strip() if probe.returncode == 0 else "unavailable"
    if not tree:
        probe = subprocess.run(["git", "status", "--porcelain=v1", "--untracked-files=all"], cwd=REPO_ROOT,
                               text=True, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        tree = ("clean" if not probe.stdout.strip() else "dirty") if probe.returncode == 0 else "unavailable"
    return head, tree, source_hash or "not supplied (standalone PROT run)"


def run_test(test_path: Path) -> dict:
    if not test_path.is_file():
        return {"name": test_path.name, "status": "BLOCKED", "returncode": None,
                "stdout": "", "stderr": f"Missing test script: {test_path}"}
    try:
        completed = subprocess.run(
            [sys.executable, str(test_path)], cwd=REPO_ROOT, text=True,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False, timeout=60,
        )
    except subprocess.TimeoutExpired as exc:
        stdout = exc.stdout.decode(errors="replace") if isinstance(exc.stdout, bytes) else (exc.stdout or "")
        stderr = exc.stderr.decode(errors="replace") if isinstance(exc.stderr, bytes) else (exc.stderr or "")
        return {"name": test_path.name, "status": "FAIL", "returncode": 1,
                "stdout": stdout, "stderr": f"{stderr}\nTimed out after 60 seconds.".strip()}
    return {"name": test_path.name,
            "status": "PASS" if completed.returncode == 0 else "FAIL",
            "returncode": completed.returncode,
            "stdout": completed.stdout, "stderr": completed.stderr}


def render_dynamic_results(
    results: list[dict], log_path: Path, log_hash: str, run_time: str,
    git_head: str, worktree_state: str, source_hash: str,
) -> str:
    passed = sum(item["status"] == "PASS" for item in results)
    failed = sum(item["status"] == "FAIL" for item in results)
    blocked = sum(item["status"] == "BLOCKED" for item in results)
    overall = "PASSED" if passed == len(results) else "FAILED" if failed else "BLOCKED"
    lines = [
        "### 7.3 Latest execution record",
        "",
        "The PROT runner updates this marked section after each execution. The detailed log is the execution evidence.",
        "",
        "**Runner command:** `python3 verification/python/protocol_tests/run_all_prot_tests.py`",
        "",
        f"**Run timestamp (UTC):** `{run_time}`",
        "",
        "### 7.4 Latest results",
        "",
        "| Test ID | Test objective | Result |",
        "|---|---|---|",
    ]
    descriptions = [
        "Logical normalized-event field contract",
        "Canonical 59-byte serializer",
        "Canonical seven-bit padding; reserved-zero event fields are PROT-010/011",
        "256-bit AXI4-Stream byte-lane mapping",
        "64-byte DDR staging-slot reference checks",
        "DMA batch framing and per-event TLAST reference checks",
        "AXI stream backpressure reference model",
        "Configured OrderBook session API; active acceptance and atomic stale/future rejection",
        "Unsupported normalized event-code rejection (0x07/0x08 and unknown codes)",
        "Book-only reserved fields and 48-bit ITCH timestamp boundary",
        "Event-specific required/unused fields across all six operations; reject without book mutation",
        "Feed-sequence, ITCH timestamp and session-ID endpoints; invalid boundaries; canonical field extraction; configured-session API",
        "Draft 2020-12 schema regression for PROT events and NT-001..NT-007 with targeted validator/property assertions",
    ]
    for i, description in enumerate(descriptions):
        lines.append(f"| PROT-{i + 1:03d} | {description} | **{results[i]['status']}** |")
    lines += [
        "",
        "| Metric | Observed result |",
        "|---|---:|",
        f"| Test scripts | {len(results)} |",
        f"| Passed | {passed} |",
        f"| Failed | {failed} |",
        f"| Blocked | {blocked} |",
        "",
        f"**Overall result:** {overall}",
        "",
        "### 7.5 Evidence and execution metadata",
        "",
        f"Execution log: `{log_path.relative_to(REPO_ROOT).as_posix()}`",
        "",
        f"SHA-256: `{log_hash}`",
        "",
        f"Python version: `{sys.version.split()[0]}`",
        f"Git HEAD: `{git_head}`; pre-run working tree: **{worktree_state}**",
        f"Source/design/vector manifest SHA-256: `{source_hash}`",
    ]
    return "\n".join(lines)


def update_report(report_path: Path, dynamic_block: str) -> None:
    if not report_path.is_file():
        raise SystemExit(f"Detailed serializer report is missing: {report_path}")
    text = report_path.read_text(encoding="utf-8")
    if START_MARKER not in text or END_MARKER not in text:
        raise SystemExit(
            f"Report is missing PROT result markers: {START_MARKER} / {END_MARKER}. "
            "The runner will not overwrite the report."
        )
    before, rest = text.split(START_MARKER, 1)
    _old_block, after = rest.split(END_MARKER, 1)
    report_path.write_text(
        before + START_MARKER + "\n" + dynamic_block + "\n" + END_MARKER + after,
        encoding="utf-8",
    )


def main() -> int:
    parser = argparse.ArgumentParser(description="Run PROT tests and update their detailed report block.")
    parser.add_argument("--report", type=Path, default=DEFAULT_REPORT,
                        help=f"Report path (default: {DEFAULT_REPORT})")
    parser.add_argument("--evidence-dir", type=Path, default=DEFAULT_EVIDENCE_DIR,
                        help=f"Evidence directory (default: {DEFAULT_EVIDENCE_DIR})")
    args = parser.parse_args()

    report_path = args.report.expanduser().resolve()
    evidence_dir = args.evidence_dir.expanduser().resolve()
    evidence_dir.mkdir(parents=True, exist_ok=True)
    log_path = evidence_dir / "protocol_tests.log"
    try:
        log_path.unlink()
    except FileNotFoundError:
        pass

    run_time = datetime.now(timezone.utc).replace(microsecond=0).isoformat()
    git_head, worktree_state, source_hash = inherited_provenance()
    results = [run_test(HERE / test_name) for test_name in TESTS]
    log_lines = [
        "M0 PROTOCOL TEST REGRESSION",
        f"Run timestamp (UTC): {run_time}",
        "Repository root: . (relative to this runner)",
        f"Git HEAD: {git_head}",
        f"Working tree before unified run: {worktree_state}",
        f"Source/design/vector manifest SHA-256: {source_hash}",
        f"Python executable: {python_executable_label()}",
        f"Python version: {sys.version.split()[0]}",
        "Scope: thirteen Python protocol/reference scripts; no RTL/DMA/board verification",
        "=" * 72,
    ]
    for result in results:
        log_lines += [
            "", f"### {result['name']} — {result['status']}",
            f"Exit code: {result['returncode']}", "--- STDOUT ---",
            result["stdout"].rstrip() or "(no standard output)",
            "--- STDERR ---", result["stderr"].rstrip() or "(no standard error)",
        ]
    passed = sum(r["status"] == "PASS" for r in results)
    failed = sum(r["status"] == "FAIL" for r in results)
    blocked = sum(r["status"] == "BLOCKED" for r in results)
    overall = "PASSED" if passed == len(results) else "FAILED" if failed else "BLOCKED"
    log_lines += ["", "=" * 72,
                  f"SUMMARY: {passed} passed, {failed} failed, {blocked} blocked, {len(results)} total",
                  f"PROTOCOL SUITE: {overall}"]
    log_path.write_text("\n".join(log_lines) + "\n", encoding="utf-8")
    log_hash = sha256_file(log_path)
    update_report(
        report_path,
        render_dynamic_results(
            results, log_path, log_hash, run_time,
            git_head, worktree_state, source_hash,
        ),
    )

    for result in results:
        print(f"{result['name']}: {result['status']}")
    print("-" * 68)
    print(f"Summary: {passed} passed, {failed} failed, {blocked} blocked, {len(results)} total")
    print(f"Log: {log_path.relative_to(REPO_ROOT).as_posix() if log_path.is_relative_to(REPO_ROOT) else log_path}")
    print(f"SHA-256: {log_hash}")
    print(f"Updated report: {report_path.relative_to(REPO_ROOT).as_posix() if report_path.is_relative_to(REPO_ROOT) else report_path}")
    print(f"PROTOCOL SUITE: {overall}")

    if failed:
        return 1
    if blocked:
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
