# Repository Update, Test and Commit Instructions

This package is intended to replace the repository's source/documentation files while preserving its existing Git history.

## 1. Back up and replace the working files

The commands below assume the repository is `~/Desktop/fpga-market-data-engine` and the downloaded ZIP is in `~/Downloads`.

```bash
cd ~/Desktop

# Keep a full safety copy of the current repository, including its .git history.
cp -a fpga-market-data-engine "fpga-market-data-engine.backup-$(date +%Y%m%d-%H%M%S)"

# Extract the update to a temporary directory.
rm -rf /tmp/fpga-market-data-engine-update
mkdir -p /tmp/fpga-market-data-engine-update
unzip -q ~/Downloads/fpga-market-data-engine-updated.zip -d /tmp/fpga-market-data-engine-update

# Replace repository source files exactly, but preserve the existing .git directory.
rsync -a --delete --exclude='.git/' \
  /tmp/fpga-market-data-engine-update/fpga-market-data-engine/ \
  ~/Desktop/fpga-market-data-engine/

cd ~/Desktop/fpga-market-data-engine
```

Do not run `rm -rf .git`, and do not copy a `.git` directory from the package. The ZIP intentionally does not contain one.

## 2. Confirm the repository and inspect the changes

```bash
git status --short
git log -1 --oneline

# The expected existing reference-model implementation commit should remain in history.
git show --stat --oneline HEAD
```

The updated working tree should contain the coordinated documentation, diagram, regression-runner and evidence changes. Review the status before staging.

## 3. Run the complete Python regression

Use the system Python 3 interpreter. The project regression uses only the Python standard library.

```bash
python3 --version
python3 verification/python/run_m0_regression.py
```

Expected suite output when all tests pass:

```text
GV: PASS (exit 0)
NT: PASS (exit 0)
PROT: PASS (exit 0)
REF: PASS (exit 0)
```

The REF runner currently contains 56 directed unit tests. The runner also writes/refreshes:

```text
verification/reports/evidence/golden_vectors.log
verification/reports/evidence/negative_tests.log
verification/reports/evidence/protocol_tests.log
verification/reports/evidence/reference_model.log
verification/reports/evidence/m0_regression.log
```

The unified runner updates the latest execution section in:

```text
docs/verification/m0_progress_dashboard.md
```

Exit codes from the unified runner:

- `0` — all active suites passed.
- `1` — one or more suites failed.
- `2` — one or more suites were blocked and none failed.
- `3` — partial run; one or more active suites were not selected.

A focused run, for example `--only REF PROT`, is useful for development but is deliberately reported as PARTIAL:

```bash
python3 verification/python/run_m0_regression.py --only REF PROT
```

Individual suites can also be run directly:

```bash
python3 verification/python/golden_vector_tests/run_golden_vectors.py
python3 verification/python/negative_tests/run_negative_test_vectors.py
python3 verification/python/protocol_tests/run_all_prot_tests.py
python3 verification/python/reference_model_tests/run_reference_model_tests.py
```

## 4. Run repository integrity checks

```bash
# Compile every Python source file without executing it.
python3 -m compileall -q software verification/python

# Parse the suite registry and all JSON vectors.
python3 - <<'PY'
import json
from pathlib import Path
for path in [Path('verification/suite_registry.json'), *Path('verification/vectors').rglob('*.json')]:
    json.loads(path.read_text(encoding='utf-8'))
print('JSON validation: PASS')
PY

# Validate all Graphviz sources and regenerate SVG files from their DOT sources.
for f in diagrams/*.dot; do
  dot -Tsvg "$f" -o "${f%.dot}.svg" || exit 1
done

# Check for whitespace errors and review the final diff.
git diff --check
git status --short
git diff --stat
```

If Graphviz is not installed, install it on Ubuntu with `sudo apt install graphviz` before running the diagram check.

## 5. Review evidence and stage the update

```bash
# Confirm all four suites are present in the latest combined evidence.
grep -E '^### (GV|NT|PROT|REF) — ' verification/reports/evidence/m0_regression.log

tail -n 12 verification/reports/evidence/m0_regression.log

# Inspect updated docs, source and generated diagrams before staging.
git diff -- README.md PACKAGE_MANIFEST.md UPDATE_INSTRUCTIONS.md
git diff -- docs/ verification/ diagrams/ software/
```

If the regression passed and the evidence/logs are satisfactory:

```bash
git add -A
git diff --cached --check
git diff --cached --stat
```

Review the staged file list. Do not stage Python `__pycache__` or `.pyc` files; `.gitignore` excludes them.

## 6. Commit message

Recommended commit subject:

```text
feat(verification): integrate REF into unified M0 regression
```

Recommended full commit message:

```text
feat(verification): integrate REF into unified M0 regression

- Activate the independent order-book reference-model suite.
- Make the M0 runner registry-driven with suite selection and timeouts.
- Preserve child-runner evidence and record PASS, FAIL, BLOCKED and NOT RUN.
- Capture Git, tracked-diff, untracked-content and source-manifest provenance.
- Restore the detailed serializer verification report and protect its sections.
- Update the M0 dashboard, verification plan and package documentation.
- Align project status with the implemented six-operation Python oracle.
- Add REF-011 boundary tests rejecting TRADE and TRADE_REVERSAL without book mutation.
- Retain explicit limits for semantic-vector coverage and hardware verification.

Host-side verification: GV, NT, PROT and REF.
No RTL, DMA or board-level verification is claimed by this change.
```

Commit:

```bash
git commit -m "feat(verification): integrate REF into unified M0 regression" \
  -m "Activate the independent order-book reference-model suite. Make the M0 runner registry-driven with suite selection, per-suite timeouts, evidence preservation, explicit statuses and Git/source provenance. Restore the detailed serializer report and align project documentation with the implemented six-operation Python oracle. Add REF-011 boundary tests confirming TRADE and TRADE_REVERSAL are rejected without displayed-book mutation; do not add trade-statistics processing. Preserve open acceptance items for semantic vectors, randomized replay, shared C/SystemVerilog definitions and hardware verification." \
  -m "Host-side verification: GV, NT, PROT and REF. No RTL, DMA or board-level verification is claimed."
```

After committing:

```bash
git status --short
git log -1 --oneline
```

The working tree should be clean. Push only when you are ready to publish the commit to your remote:

```bash
git push
```
