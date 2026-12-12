#!/usr/bin/env python3
"""Run the independent order-book reference-model tests.

Run from any working directory:
    python3 verification/python/reference_model_tests/run_reference_model_tests.py

The runner writes reproducible text evidence to:
    verification/reports/evidence/reference_model.log
"""
from __future__ import annotations

import hashlib
import io
import platform
import subprocess
import sys
import unittest
from datetime import datetime, timezone
from pathlib import Path

TEST_DIR = Path(__file__).resolve().parent
PYTHON_DIR = TEST_DIR.parent
REPO_ROOT = TEST_DIR.parents[2]
EVIDENCE_DIR = REPO_ROOT / "verification" / "reports" / "evidence"
LOG_PATH = EVIDENCE_DIR / "reference_model.log"


def source_digest() -> str:
    roots = [REPO_ROOT / "software" / "reference_engine", TEST_DIR]
    files = sorted(
        path
        for root in roots
        for path in root.rglob("*.py")
        if "__pycache__" not in path.parts
    )
    digest = hashlib.sha256()
    for path in files:
        digest.update(path.relative_to(REPO_ROOT).as_posix().encode("utf-8") + b"\0")
        digest.update(path.read_bytes() + b"\0")
    return digest.hexdigest()


def git_head() -> str:
    try:
        result = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=REPO_ROOT,
            text=True,
            capture_output=True,
            check=False,
        )
        return result.stdout.strip() if result.returncode == 0 else "unavailable"
    except OSError:
        return "unavailable"


def main() -> int:
    sys.path.insert(0, str(REPO_ROOT))
    suite = unittest.defaultTestLoader.discover(
        start_dir=str(TEST_DIR),
        pattern="test_*.py",
        top_level_dir=str(PYTHON_DIR),
    )
    output = io.StringIO()
    result = unittest.TextTestRunner(stream=output, verbosity=2).run(suite)

    summary = "PASSED" if result.wasSuccessful() else "FAILED"
    header = "\n".join(
        [
            "M0.3 Python reference-model verification",
            f"Timestamp UTC: {datetime.now(timezone.utc).isoformat()}",
            f"Python: {platform.python_version()}",
            f"Platform: {platform.platform()}",
            f"Git HEAD at test time: {git_head()}",
            f"Source SHA-256: {source_digest()}",
            "Scope: six displayed-book operations; no trade-statistics engine",
            "",
        ]
    )
    body = output.getvalue()
    trailer = (
        f"\nRESULT: {summary}\n"
        f"Tests run: {result.testsRun}\n"
        f"Failures: {len(result.failures)}\n"
        f"Errors: {len(result.errors)}\n"
    )
    report = header + body + trailer

    EVIDENCE_DIR.mkdir(parents=True, exist_ok=True)
    LOG_PATH.write_text(report, encoding="utf-8")
    print(report, end="")
    print(f"Evidence: {LOG_PATH.relative_to(REPO_ROOT)}")
    return 0 if result.wasSuccessful() else 1


if __name__ == "__main__":
    raise SystemExit(main())
