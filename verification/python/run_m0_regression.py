#!/usr/bin/env python3
"""Run the registry-defined M0 Python regression suites.

Default command (all active suites):
    python3 verification/python/run_m0_regression.py

Optional focused run:
    python3 verification/python/run_m0_regression.py --only REF PROT RND TRACE

Exit codes:
    0 = every active suite selected for the run passed
    1 = one or more suites failed
    2 = one or more suites were blocked and none failed
    3 = partial run (one or more active suites were not selected)

The runner is registry-driven, applies a timeout to each child runner, records
Git/source provenance, preserves child-owned evidence logs, and records
NOT RUN states without treating older evidence as current-run evidence.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
REGISTRY_PATH = REPO_ROOT / "verification" / "suite_registry.json"
EVIDENCE_DIR = REPO_ROOT / "verification" / "reports" / "evidence"
LOG_PATH = EVIDENCE_DIR / "m0_regression.log"
DASHBOARD_PATH = REPO_ROOT / "docs" / "verification" / "m0_progress_dashboard.md"
DASHBOARD_START = "<!-- UNIFIED_REGRESSION_RESULTS_START -->"
DASHBOARD_END = "<!-- UNIFIED_REGRESSION_RESULTS_END -->"


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def python_executable_label() -> str:
    """Return a repository-portable interpreter label, never an absolute path."""
    executable = Path(sys.executable)
    try:
        relative = executable.absolute().relative_to(REPO_ROOT.resolve())
    except ValueError:
        return f"system interpreter ({executable.name or 'python'})"
    return f"repository-local interpreter ({relative.as_posix()})"


def run_git(args: list[str], *, binary: bool = False) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["git", *args], cwd=REPO_ROOT,
        stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        check=False, text=not binary,
    )


def git_metadata() -> dict[str, str]:
    """Capture HEAD, status, tracked diff and untracked content hashes."""
    try:
        top = run_git(["rev-parse", "--show-toplevel"])
        if top.returncode != 0 or Path(top.stdout.strip()).resolve() != REPO_ROOT.resolve():
            raise RuntimeError("repository-local Git metadata unavailable")
        head = run_git(["rev-parse", "HEAD"])
        status = run_git(["status", "--porcelain=v1", "--untracked-files=all"])
        tracked_diff = run_git(["diff", "--binary", "HEAD"], binary=True)
        untracked_list = run_git(["ls-files", "--others", "--exclude-standard", "-z"], binary=True)
        if head.returncode or status.returncode or tracked_diff.returncode or untracked_list.returncode:
            raise RuntimeError("Git metadata command failed")

        untracked_digest = hashlib.sha256()
        untracked_paths = [p for p in untracked_list.stdout.split(b"\0") if p]
        for raw_path in sorted(untracked_paths):
            path = REPO_ROOT / raw_path.decode("utf-8", errors="surrogateescape")
            untracked_digest.update(raw_path + b"\0")
            if path.is_file():
                untracked_digest.update(path.read_bytes())
            untracked_digest.update(b"\0")

        status_text = status.stdout.rstrip()
        return {
            "head": head.stdout.strip(),
            "tree": "clean" if not status_text else "dirty",
            "status": status_text or "(clean)",
            "tracked_diff_hash": sha256_bytes(tracked_diff.stdout),
            "untracked_hash": untracked_digest.hexdigest(),
            "untracked_count": str(len(untracked_paths)),
        }
    except (OSError, RuntimeError, UnicodeError):
        return {
            "head": "unavailable (no usable repository-local Git metadata)",
            "tree": "unavailable",
            "status": "unavailable",
            "tracked_diff_hash": "unavailable",
            "untracked_hash": "unavailable",
            "untracked_count": "unavailable",
        }


def source_manifest_hash() -> str:
    """Hash source, design contracts, vectors and diagrams (not run evidence)."""
    roots = [
        REPO_ROOT / "README.md",
        REPO_ROOT / "PACKAGE_MANIFEST.md",
        REPO_ROOT / "requirements-dev.txt",
        REPO_ROOT / "docs",
        REPO_ROOT / "software",
        REPO_ROOT / "hardware",
        REPO_ROOT / "verification" / "python",
        REPO_ROOT / "verification" / "vectors",
        REPO_ROOT / "verification" / "schemas",
        REPO_ROOT / "verification" / "traceability",
        REGISTRY_PATH,
        REPO_ROOT / "diagrams",
    ]
    suffixes = {".md", ".py", ".json", ".c", ".h", ".sv", ".v", ".svh", ".vh", ".dot", ".svg"}
    # The unified runner rewrites the dashboard after computing this digest.
    # Exclude that generated status block so consecutive identical source runs
    # have a stable design/source manifest. Generated reports/logs are not
    # design inputs. Include verification/schemas so the event contract schema
    # is part of the provenance hash.
    excluded = {REPO_ROOT / "docs" / "verification" / "m0_progress_dashboard.md"}
    files: set[Path] = set()
    for root in roots:
        if root.is_file():
            files.add(root)
        elif root.is_dir():
            files.update(
                p for p in root.rglob("*")
                if p.is_file() and p.suffix.lower() in suffixes
                and p not in excluded and "__pycache__" not in p.parts
            )
    digest = hashlib.sha256()
    for path in sorted(files, key=lambda p: p.relative_to(REPO_ROOT).as_posix()):
        relative = path.relative_to(REPO_ROOT).as_posix()
        digest.update(relative.encode("utf-8") + b"\0")
        digest.update(path.read_bytes() + b"\0")
    return digest.hexdigest()


def load_registry() -> tuple[dict[str, Any], list[dict[str, Any]]]:
    if not REGISTRY_PATH.is_file():
        raise SystemExit(f"Missing suite registry: {REGISTRY_PATH}")
    try:
        registry = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise SystemExit(f"Cannot read suite registry: {exc}") from exc
    suites = registry.get("suites")
    if not isinstance(suites, list):
        raise SystemExit("Invalid suite registry: 'suites' must be a list")
    seen: set[str] = set()
    for suite in suites:
        if not isinstance(suite, dict) or not suite.get("id"):
            raise SystemExit("Invalid suite registry: every suite requires an id")
        suite_id = str(suite["id"])
        if suite_id in seen:
            raise SystemExit(f"Invalid suite registry: duplicate suite id {suite_id}")
        seen.add(suite_id)
        if suite.get("active", False):
            if not suite.get("runner"):
                raise SystemExit(f"Active suite {suite_id} has no runner")
            if suite.get("evidence_capture", "stdout") not in {"stdout", "child_runner"}:
                raise SystemExit(f"Suite {suite_id} has invalid evidence_capture mode")
            evidence = suite.get("evidence")
            if evidence and (Path(evidence).is_absolute() or ".." in Path(evidence).parts):
                raise SystemExit(f"Suite {suite_id} has unsafe evidence path")
    return registry, suites


def suite_status(code: int) -> str:
    if code == 0:
        return "PASS"
    if code == 2:
        return "BLOCKED"
    return "FAIL"


def run_suite(
    suite: dict[str, Any], timeout_seconds: int, child_env: dict[str, str]
) -> dict[str, Any]:
    suite_id = suite["id"]
    relative_runner = Path(suite["runner"])
    runner_path = REPO_ROOT / relative_runner
    if not runner_path.is_file():
        return {
            "id": suite_id, "status": "BLOCKED", "code": 2,
            "stdout": "", "stderr": f"Missing suite runner: {relative_runner.as_posix()}",
            "command": f"{python_executable_label()} {relative_runner.as_posix()}",
        }
    command = [sys.executable, str(runner_path)]
    try:
        completed = subprocess.run(
            command, cwd=REPO_ROOT, text=True,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=child_env,
            check=False, timeout=timeout_seconds,
        )
        code = completed.returncode
        stdout, stderr = completed.stdout, completed.stderr
    except subprocess.TimeoutExpired as exc:
        code = 1
        stdout = exc.stdout.decode(errors="replace") if isinstance(exc.stdout, bytes) else (exc.stdout or "")
        stderr_part = exc.stderr.decode(errors="replace") if isinstance(exc.stderr, bytes) else (exc.stderr or "")
        stderr = f"{stderr_part}\nSuite timeout after {timeout_seconds} seconds.".strip()
    except OSError as exc:
        code, stdout, stderr = 2, "", f"Could not start suite runner: {exc}"
    return {
        "id": suite_id, "status": suite_status(code), "code": code,
        "stdout": stdout, "stderr": stderr,
        "command": f"{python_executable_label()} {relative_runner.as_posix()}",
    }


def save_suite_evidence(suite: dict[str, Any], result: dict[str, Any]) -> str:
    """Save stdout evidence or preserve a child runner's native evidence log."""
    filename = suite.get("evidence")
    if not filename:
        return "not configured"
    path = EVIDENCE_DIR / filename
    mode = suite.get("evidence_capture", "stdout")
    if mode == "stdout":
        content = result["stdout"].rstrip()
        if result["stderr"].strip():
            content += "\n\n--- STDERR ---\n" + result["stderr"].rstrip()
        path.write_text(content + "\n", encoding="utf-8")
        return "parent-captured stdout"
    if path.is_file():
        return "child-runner evidence preserved"
    fallback = [
        f"PARENT FALLBACK EVIDENCE — child runner did not create {filename}",
        f"Suite: {suite['id']}", f"Result: {result['status']}",
        f"Exit code: {result['code']}", "", result["stdout"].rstrip(),
    ]
    if result["stderr"].strip():
        fallback += ["", "--- STDERR ---", result["stderr"].rstrip()]
    path.write_text("\n".join(fallback) + "\n", encoding="utf-8")
    return "parent fallback (child log missing)"


def update_dashboard(block: str) -> None:
    if not DASHBOARD_PATH.is_file():
        return
    text = DASHBOARD_PATH.read_text(encoding="utf-8")
    if DASHBOARD_START not in text or DASHBOARD_END not in text:
        raise SystemExit("Dashboard is missing unified-regression result markers")
    before, remainder = text.split(DASHBOARD_START, 1)
    _old, after = remainder.split(DASHBOARD_END, 1)
    DASHBOARD_PATH.write_text(
        before + DASHBOARD_START + "\n" + block.rstrip() + "\n" + DASHBOARD_END + after,
        encoding="utf-8",
    )


def main() -> int:
    registry, suites = load_registry()
    active_suites = [suite for suite in suites if suite.get("active", False)]
    inactive_suites = [suite for suite in suites if not suite.get("active", False)]

    parser = argparse.ArgumentParser(description="Run the registry-defined M0 Python regression suites.")
    parser.add_argument("--only", nargs="+", metavar="SUITE",
                        help="Run only selected active suite IDs (GV GEN NT PROT REF SEM RND TRACE).")
    parser.add_argument("--timeout", type=int, default=300,
                        help="Maximum seconds per suite runner (default: 300).")
    args = parser.parse_args()
    if args.timeout < 1:
        raise SystemExit("--timeout must be at least one second")

    active_ids = {suite["id"] for suite in active_suites}
    selected_ids = set(args.only) if args.only else active_ids
    unknown = selected_ids - active_ids
    if unknown:
        raise SystemExit(f"Unknown or inactive suite IDs: {', '.join(sorted(unknown))}")

    # Capture provenance before this runner removes or rewrites any evidence.
    # This records the actual pre-run working tree rather than temporary log deletions.
    run_time = datetime.now(timezone.utc).replace(microsecond=0).isoformat()
    git = git_metadata()
    source_hash = source_manifest_hash()

    EVIDENCE_DIR.mkdir(parents=True, exist_ok=True)
    child_env = os.environ.copy()
    child_env["M0_REGRESSION_GIT_HEAD"] = git["head"]
    child_env["M0_REGRESSION_WORKTREE"] = git["tree"]
    child_env["M0_REGRESSION_SOURCE_HASH"] = source_hash
    # Clear only evidence that will be regenerated in this invocation. Evidence
    # belonging to omitted --only suites is retained but explicitly marked NOT RUN.
    for suite in active_suites:
        if suite["id"] in selected_ids and suite.get("evidence"):
            try:
                (EVIDENCE_DIR / suite["evidence"]).unlink()
            except FileNotFoundError:
                pass
    results: list[dict[str, Any]] = []
    evidence_notes: dict[str, str] = {}
    log_lines = [
        "M0 UNIFIED PYTHON REGRESSION",
        f"Run timestamp (UTC): {run_time}",
        "Repository root: . (relative to this runner)",
        f"Git HEAD: {git['head']}",
        f"Working tree before run: {git['tree']}",
        f"Tracked diff from HEAD SHA-256: {git['tracked_diff_hash']}",
        f"Untracked content SHA-256: {git['untracked_hash']}",
        f"Untracked file count: {git['untracked_count']}",
        f"Git status before run:\n{git['status']}",
        f"Design/source/vector manifest SHA-256: {source_hash}",
        f"Python executable: {python_executable_label()}",
        f"Python version: {sys.version.split()[0]}",
        f"Platform: {platform.platform()}",
        f"Per-suite timeout: {args.timeout} seconds",
        "=" * 78,
    ]

    for suite in active_suites:
        suite_id = suite["id"]
        if suite_id not in selected_ids:
            results.append({"id": suite_id, "status": "NOT RUN", "code": None,
                            "stdout": "", "stderr": "Excluded by --only selection.",
                            "command": "not executed"})
            evidence_notes[suite_id] = "NOT RUN; any pre-existing log is not current-run evidence"
            log_lines += [
                "", f"### {suite_id} — NOT RUN",
                "Reason: Excluded by --only selection.",
                "Any pre-existing suite evidence is retained but is not current-run evidence.",
            ]
            continue
        result = run_suite(suite, args.timeout, child_env)
        results.append(result)
        evidence_notes[suite_id] = save_suite_evidence(suite, result)
        log_lines += [
            "", f"### {suite_id} — {result['status']}",
            f"Purpose: {suite.get('purpose', '')}",
            f"Verification layer: {suite.get('verification_layer', 'not specified')}",
            f"Command: {result['command']}", f"Exit code: {result['code']}",
            f"Evidence handling: {evidence_notes[suite_id]}",
            "--- STDOUT ---", result["stdout"].rstrip() or "(no standard output)",
            "--- STDERR ---", result["stderr"].rstrip() or "(no standard error)",
        ]

    for suite in inactive_suites:
        log_lines += [
            "", f"### {suite['id']} — NOT RUN (inactive)",
            f"Reason: {suite.get('not_run_reason', 'Suite is registered as inactive.')}",
        ]

    passed = sum(result["status"] == "PASS" for result in results)
    failed = sum(result["status"] == "FAIL" for result in results)
    blocked = sum(result["status"] == "BLOCKED" for result in results)
    not_run = sum(result["status"] == "NOT RUN" for result in results)
    all_active_ran = not_run == 0
    overall = "FAILED" if failed else "BLOCKED" if blocked else "PARTIAL — NOT ALL ACTIVE SUITES RUN" if not all_active_ran else "PASSED"

    log_lines += ["", "EVIDENCE ARTIFACT SHA-256"]
    for suite, result in zip(active_suites, results):
        evidence_name = suite.get("evidence")
        if result["status"] == "NOT RUN":
            log_lines.append(f"{suite['id']}: {evidence_notes[suite['id']]}")
            continue
        if evidence_name:
            evidence_path = EVIDENCE_DIR / evidence_name
            if evidence_path.is_file():
                log_lines.append(
                    f"{suite['id']} ({evidence_path.relative_to(REPO_ROOT).as_posix()}): "
                    f"{sha256_bytes(evidence_path.read_bytes())}"
                )
            else:
                log_lines.append(f"{suite['id']}: evidence file missing")
        else:
            log_lines.append(f"{suite['id']}: no evidence file configured")

    log_lines += [
        "", "=" * 78,
        f"SUMMARY: {passed} passed, {failed} failed, {blocked} blocked, {not_run} active suites not run, {len(active_suites)} active suites",
        f"REGISTERED INACTIVE SUITES: {len(inactive_suites)}",
        f"ACTIVE M0 PYTHON REGRESSION: {overall}",
        "OVERALL M0 MILESTONE STATUS: OPEN (milestone acceptance is broader than this regression run)",
    ]
    LOG_PATH.write_text("\n".join(log_lines) + "\n", encoding="utf-8")
    log_hash = sha256_bytes(LOG_PATH.read_bytes())

    rows = []
    for result in results:
        code_text = "—" if result["code"] is None else str(result["code"])
        rows.append(f"| {result['id']} | {result['status']} | {code_text} |")
    for suite in inactive_suites:
        rows.append(f"| {suite['id']} | NOT RUN (inactive) | — |")
    status_block = "\n".join([
        f"Run timestamp (UTC): `{run_time}`",
        "",
        f"**Active-suite result: {overall}**",
        "",
        "| Suite | Result | Exit code |",
        "|---|---|---:|",
        *rows,
        "",
        f"Python: `{sys.version.split()[0]}` ({python_executable_label()})",
        f"Source/design/vector manifest SHA-256: `{source_hash}`",
        f"Git HEAD: `{git['head']}`; working tree before run: **{git['tree']}**",
        f"Tracked diff SHA-256: `{git['tracked_diff_hash']}`",
        f"Untracked content SHA-256: `{git['untracked_hash']}`",
        f"Combined log: `verification/reports/evidence/m0_regression.log`",
        f"Combined log SHA-256: `{log_hash}`",
        "",
        "A partial `--only` run is explicitly reported as PARTIAL. A passing Python suite proves only its registered host-side scope; it does not establish RTL, DMA, integration or board-level correctness. The overall M0 milestone remains OPEN until M0.1–M0.5 acceptance criteria are met.",
    ])
    update_dashboard(status_block)

    print(f"M0 active-suite regression: {overall}")
    for result in results:
        code_suffix = "" if result["code"] is None else f" (exit {result['code']})"
        print(f"{result['id']}: {result['status']}{code_suffix}")
    for suite in inactive_suites:
        print(f"{suite['id']}: NOT RUN (inactive)")
    print(f"Combined evidence: {LOG_PATH.relative_to(REPO_ROOT).as_posix()}")
    print(f"SHA-256: {log_hash}")
    print(f"Source/design/vector manifest SHA-256: {source_hash}")
    print(f"Git HEAD: {git['head']}")

    if failed:
        return 1
    if blocked:
        return 2
    if not all_active_ran:
        return 3
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
