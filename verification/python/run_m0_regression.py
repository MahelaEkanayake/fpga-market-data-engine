#!/usr/bin/env python3
"""Run the registered M0 Python suites and preserve reproducible evidence.

Run all active suites from any working directory:
    python3 verification/python/run_m0_regression.py

Run selected active suites (unselected suites are reported as NOT RUN):
    python3 verification/python/run_m0_regression.py --only GV PROT

Git provenance is captured when this directory is inside its own Git worktree.
An exported source archive without .git is explicitly reported as not commit-bound.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import platform
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
VERIFICATION_DIR = REPO_ROOT / "verification"
EVIDENCE_DIR = VERIFICATION_DIR / "reports" / "evidence"
LOG_PATH = EVIDENCE_DIR / "m0_regression.log"
REGISTRY_PATH = VERIFICATION_DIR / "suite_registry.json"
DASHBOARD_PATH = REPO_ROOT / "docs" / "verification" / "m0_progress_dashboard.md"


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def load_registry() -> dict:
    registry = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
    if registry.get("schema_version") != 1 or not isinstance(registry.get("suites"), list):
        raise ValueError("Unsupported or malformed verification suite registry")
    ids = [item.get("id") for item in registry["suites"]]
    if len(ids) != len(set(ids)):
        raise ValueError("Duplicate suite IDs in verification suite registry")
    return registry


def manifest_hash() -> str:
    """Hash design contracts, implementation/config sources, diagrams and vectors.

    This is an input-manifest hash, not a hash of the entire repository or of
    generated evidence. Generated report/log files are deliberately excluded.
    """
    roots = [
        REPO_ROOT / "README.md",
        REPO_ROOT / "PACKAGE_MANIFEST.md",
        REPO_ROOT / "docs" / "requirements",
        REPO_ROOT / "docs" / "protocol",
        REPO_ROOT / "docs" / "architecture",
        REPO_ROOT / "docs" / "performance",
        REPO_ROOT / "docs" / "verification" / "verification_plan.md",
        REPO_ROOT / "software",
        REPO_ROOT / "hardware" / "rtl",
        REPO_ROOT / "hardware" / "testbenches",
        REPO_ROOT / "hardware" / "vivado",
        REPO_ROOT / "constraints",
        REPO_ROOT / "specs",
        REPO_ROOT / "diagrams",
        REPO_ROOT / "verification" / "python",
        REPO_ROOT / "verification" / "vectors",
        REGISTRY_PATH,
    ]
    relevant_suffixes = {
        ".md", ".py", ".json", ".c", ".h", ".sv", ".v", ".svh", ".vh",
        ".dot", ".xdc", ".tcl", ".xpr", ".xci", ".xml", ".bd", ".coe", ".mem",
    }
    files: list[Path] = []
    for root in roots:
        if root.is_file():
            files.append(root)
        elif root.exists():
            files.extend(
                path for path in root.rglob("*")
                if path.is_file() and path.suffix.lower() in relevant_suffixes
            )
    digest = hashlib.sha256()
    for path in sorted(set(files), key=lambda item: item.relative_to(REPO_ROOT).as_posix()):
        rel = path.relative_to(REPO_ROOT).as_posix()
        digest.update(rel.encode("utf-8") + b"\0")
        digest.update(path.read_bytes() + b"\0")
    return digest.hexdigest()


def git_metadata() -> dict[str, str]:
    """Capture HEAD, tracked diff and untracked content fingerprints pre-run."""
    unavailable = {
        "head": "unavailable (no repository-local .git metadata)",
        "tree": "unavailable", "tracked_diff_hash": "unavailable",
        "untracked_hash": "unavailable", "status": "unavailable",
    }
    try:
        top = subprocess.run(
            ["git", "rev-parse", "--show-toplevel"], cwd=REPO_ROOT, text=True,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False,
        )
        if top.returncode != 0 or Path(top.stdout.strip()).resolve() != REPO_ROOT.resolve():
            return unavailable
        head = subprocess.run(
            ["git", "rev-parse", "HEAD"], cwd=REPO_ROOT, text=True,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False,
        )
        status = subprocess.run(
            ["git", "status", "--porcelain=v1", "--untracked-files=all"], cwd=REPO_ROOT,
            text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False,
        )
        diff = subprocess.run(
            ["git", "diff", "--binary", "HEAD"], cwd=REPO_ROOT,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False,
        )
        status_text = status.stdout.rstrip()
        untracked_digest = hashlib.sha256()
        untracked_paths = []
        for line in status.stdout.splitlines():
            if line.startswith("?? "):
                rel = line[3:]
                candidate = REPO_ROOT / rel
                if candidate.is_file():
                    untracked_paths.append((rel, candidate))
        for rel, candidate in sorted(untracked_paths):
            untracked_digest.update(rel.encode("utf-8") + b"\0")
            untracked_digest.update(candidate.read_bytes() + b"\0")
        return {
            "head": head.stdout.strip() if head.returncode == 0 else "unavailable (HEAD read failed)",
            "tree": "clean" if not status_text else "dirty",
            "tracked_diff_hash": sha256_bytes(diff.stdout) if diff.returncode == 0 else "unavailable",
            "untracked_hash": untracked_digest.hexdigest(),
            "status": status_text if status_text else "(clean)",
        }
    except OSError:
        return {**unavailable, "head": "unavailable (Git executable not found)"}


def suite_status(return_code: int | None) -> str:
    if return_code is None:
        return "NOT RUN"
    if return_code == 0:
        return "PASS"
    if return_code == 2:
        return "BLOCKED"
    return "FAIL"


def update_dashboard(run_time: str, rows: list[tuple[str, int | None]],
                     git: dict[str, str], source_hash: str, log_hash: str,
                     python_version: str) -> None:
    """Refresh only the machine-generated result block in the M0 dashboard."""
    if not DASHBOARD_PATH.is_file():
        raise FileNotFoundError(f"M0 progress dashboard not found: {DASHBOARD_PATH}")
    text = DASHBOARD_PATH.read_text(encoding="utf-8")
    start_marker = "### Unified M0 regression run"
    end_marker = "### PROT ownership and interpretation"
    if start_marker not in text or end_marker not in text:
        raise RuntimeError("Unified regression markers are missing from the M0 dashboard")
    statuses = [f"| {name} | {suite_status(code)} | {code if code is not None else '—'} |" for name, code in rows]
    active_codes = [code for _name, code in rows if code is not None]
    passed = sum(code == 0 for code in active_codes)
    blocked = sum(code == 2 for code in active_codes)
    failed = len(active_codes) - passed - blocked
    not_run = sum(code is None for _name, code in rows)
    status = "FAILED" if failed else "BLOCKED" if blocked else "PARTIAL — SOME ACTIVE SUITES NOT RUN" if not_run else "PASSED"
    if git["head"].startswith("unavailable"):
        git_note = "**Unavailable:** this exported source archive does not include `.git`; this run is not commit-bound."
    else:
        git_note = (
            f"HEAD `{git['head']}`; working tree **{git['tree']}**; "
            f"pre-run tracked-diff SHA-256 `{git['tracked_diff_hash']}`; "
            f"pre-run untracked-content SHA-256 `{git['untracked_hash']}`."
        )
    lines = [
        start_marker, "",
        f"Run timestamp (UTC): `{run_time}`", "",
        f"Overall active-suite result: **{status}**", "",
        "| Suite | Result | Exit code |", "|---|---|---:|", *statuses, "",
        f"Python: `{python_version}` (`{sys.executable}`)", "",
        f"Design/source/configuration/vector manifest SHA-256: `{source_hash}`", "",
        "The input-manifest hash covers the documented design contracts, software, available RTL/testbench/Vivado/constraint sources, DOT diagrams, verification code, suite registry and vectors. It is not a whole-repository hash and excludes generated evidence.", "",
        "Combined log: `verification/reports/evidence/m0_regression.log`", "",
        f"Combined log SHA-256: `{log_hash}`", "",
        f"Git provenance: {git_note}", "",
        "Registered but not active: REF — NOT RUN (the independent order-book reference model is not implemented yet).", "",
        end_marker,
    ]
    before, rest = text.split(start_marker, 1)
    _old, after = rest.split(end_marker, 1)
    DASHBOARD_PATH.write_text(before + "\n".join(lines) + after, encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Run registered M0 Python suites and preserve evidence.")
    parser.add_argument("--only", nargs="+", choices=["GV", "NT", "PROT"],
                        help="Run only the selected active suites; other active suites are recorded as NOT RUN.")
    args = parser.parse_args()
    registry = load_registry()
    active_suites = [item for item in registry["suites"] if item.get("active", False)]
    planned_suites = [item for item in registry["suites"] if not item.get("active", False)]
    if args.only:
        unknown = set(args.only) - {item["id"] for item in active_suites}
        if unknown:
            raise SystemExit(f"Unknown or inactive suite IDs: {', '.join(sorted(unknown))}")
        selected = set(args.only)
    else:
        selected = {item["id"] for item in active_suites}

    EVIDENCE_DIR.mkdir(parents=True, exist_ok=True)
    # Remove prior per-suite evidence before execution to prevent stale logs being reused.
    for item in active_suites:
        name = item.get("evidence")
        if name and item["id"] in selected:
            try:
                (EVIDENCE_DIR / name).unlink()
            except FileNotFoundError:
                pass

    run_time = datetime.now(timezone.utc).replace(microsecond=0).isoformat()
    git = git_metadata()
    source_hash = manifest_hash()
    results: list[tuple[str, int | None]] = []
    log_lines = [
        "M0 UNIFIED REGRESSION", f"Run timestamp (UTC): {run_time}", "Repository root: .",
        f"Git HEAD: {git['head']}", f"Working tree: {git['tree']}",
        f"Pre-run tracked diff from HEAD SHA-256: {git['tracked_diff_hash']}",
        f"Pre-run untracked content SHA-256: {git['untracked_hash']}",
        f"Git status: {git['status']}",
        f"Design/source/configuration/vector manifest SHA-256: {source_hash}",
        f"Python executable: {sys.executable}", f"Python version: {sys.version.split()[0]}",
        f"Platform: {platform.platform()}", "=" * 76,
    ]
    for item in active_suites:
        suite_id = item["id"]
        if suite_id not in selected:
            results.append((suite_id, None))
            log_lines += ["", f"### {suite_id} — NOT RUN", "Reason: Excluded by --only selection."]
            continue
        rel = Path(item["runner"])
        script = REPO_ROOT / rel
        if not script.is_file():
            code, stdout, stderr = 2, "", f"Missing suite runner: {rel.as_posix()}"
        else:
            try:
                completed = subprocess.run(
                    [sys.executable, str(script)], cwd=REPO_ROOT, text=True,
                    stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False, timeout=300,
                )
                code, stdout, stderr = completed.returncode, completed.stdout, completed.stderr
            except subprocess.TimeoutExpired as exc:
                code = 1
                stdout = exc.stdout.decode(errors="replace") if isinstance(exc.stdout, bytes) else (exc.stdout or "")
                stderr = (exc.stderr.decode(errors="replace") if isinstance(exc.stderr, bytes) else (exc.stderr or "")) + "\nSuite timeout after 300 seconds."
        results.append((suite_id, code))
        evidence_name = item.get("evidence")
        # Some suite runners create a richer native log (for PROT this includes
        # each subtest's stdout/stderr/exit code). Preserve that file instead of
        # replacing it with only the parent-captured console summary.
        if evidence_name and item.get("evidence_capture", "stdout") == "stdout":
            content = stdout.rstrip()
            if stderr.strip():
                content += "\n\n--- STDERR ---\n" + stderr.rstrip()
            (EVIDENCE_DIR / evidence_name).write_text(content + "\n", encoding="utf-8")
        log_lines += [
            "", f"### {suite_id} — {suite_status(code)}", f"Purpose: {item.get('purpose', '')}",
            f"Runner: {rel.as_posix()}", f"Exit code: {code}", "--- STDOUT ---",
            stdout.rstrip() or "(no standard output)", "--- STDERR ---", stderr.rstrip() or "(no standard error)",
        ]
    log_lines += ["", "REGISTERED BUT NOT ACTIVE SUITES"]
    for item in planned_suites:
        log_lines += [f"{item['id']}: NOT RUN — {item.get('not_run_reason', 'not active')}" ]
    log_lines += ["", "EVIDENCE ARTIFACT SHA-256"]
    for item in active_suites:
        evidence_name = item.get("evidence")
        if not evidence_name:
            continue
        evidence_file = EVIDENCE_DIR / evidence_name
        if item["id"] not in selected:
            log_lines.append(f"{item['id']}: NOT RUN in this invocation; any prior evidence file was preserved and is not current-run evidence")
        elif evidence_file.is_file():
            log_lines.append(f"{item['id']} ({evidence_file.relative_to(REPO_ROOT).as_posix()}): {sha256_bytes(evidence_file.read_bytes())}")
        else:
            log_lines.append(f"{item['id']}: evidence file missing")
    passed = sum(code == 0 for _, code in results if code is not None)
    blocked = sum(code == 2 for _, code in results if code is not None)
    failed = sum(code not in (0, 2, None) for _, code in results)
    not_run = sum(code is None for _, code in results)
    overall = "FAILED" if failed else "BLOCKED" if blocked else "PARTIAL — NOT ALL ACTIVE SUITES RUN" if not_run else "PASSED"
    log_lines += ["", "=" * 76,
                  f"SUMMARY: {passed} passed, {failed} failed, {blocked} blocked, {not_run} not run, {len(results)} active suites",
                  "M0 ACTIVE REGRESSION: " + overall]
    LOG_PATH.write_text("\n".join(log_lines) + "\n", encoding="utf-8")
    log_hash = sha256_bytes(LOG_PATH.read_bytes())
    update_dashboard(run_time, results, git, source_hash, log_hash, sys.version.split()[0])

    print(f"M0 active-suite regression: {overall}")
    for name, code in results:
        print(f"{name}: {suite_status(code)}" + (f" (exit {code})" if code is not None else ""))
    for item in planned_suites:
        print(f"{item['id']}: NOT RUN (inactive — {item.get('not_run_reason', 'not implemented')})")
    print(f"Combined evidence: {LOG_PATH.relative_to(REPO_ROOT).as_posix()}")
    print(f"SHA-256: {log_hash}")
    print(f"Design/source/configuration/vector manifest SHA-256: {source_hash}")
    print(f"Git HEAD: {git['head']}")
    return 1 if failed else 2 if blocked else 3 if not_run else 0


if __name__ == "__main__":
    raise SystemExit(main())
