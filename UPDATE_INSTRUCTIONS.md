# Repository Replacement, Verification and Commit Instructions

This update is a complete source-tree replacement package for the current `fpga-market-data-engine` repository. It intentionally excludes `.git/` so your existing repository history and remote configuration are preserved.

## 1. Download and verify the package

Download `fpga-market-data-engine-updated.zip` and its `.sha256` file into `~/Downloads`.

```bash
cd ~/Downloads
sha256sum -c fpga-market-data-engine-updated.zip.sha256
```

Expected result:

```text
fpga-market-data-engine-updated.zip: OK
```

## 2. Back up the current repository and replace its files

The commands below assume the current repository is `~/Desktop/fpga-market-data-engine`. Change that path if yours is elsewhere.

```bash
cd ~/Desktop

# Preserve a complete backup, including the current .git directory.
BACKUP="fpga-market-data-engine.backup-$(date +%Y%m%d-%H%M%S)"
cp -a fpga-market-data-engine "$BACKUP"
echo "Backup created: $BACKUP"

# Extract the package outside the working repository.
rm -rf /tmp/fpga-market-data-engine-update
mkdir -p /tmp/fpga-market-data-engine-update
unzip -q ~/Downloads/fpga-market-data-engine-updated.zip -d /tmp/fpga-market-data-engine-update

# Replace all repository files while explicitly preserving the existing Git metadata.
rsync -a --delete --exclude='.git/' \
  /tmp/fpga-market-data-engine-update/fpga-market-data-engine/ \
  ~/Desktop/fpga-market-data-engine/

cd ~/Desktop/fpga-market-data-engine
```

The ZIP does not contain `.git/`. The `rsync` exclusion preserves your existing `.git/` directory, commit history, branches and remote configuration. The backup allows full restoration if needed.

## 3. Run the full regression

```bash
python3 --version
python3 -m compileall -q software verification/python
python3 verification/python/run_m0_regression.py --timeout 120
```

Expected result:

```text
GV: PASS (exit 0)
NT: PASS (exit 0)
PROT: PASS (exit 0)
REF: PASS (exit 0)
```

Current host-side evidence represented by this package:

- GV: 7/7 golden vectors.
- NT: 7/7 negative cases.
- PROT: 10/10 protocol scripts.
- REF: 57/57 directed reference-model tests.

The evidence units differ and must not be summed as a single assertion count. These results do not establish RTL, AXI/DMA integration, Vivado implementation or board-level correctness.

## 4. Run repository-integrity checks

```bash
# Parse every JSON vector and the suite registry.
python3 - <<'PY'
import json
from pathlib import Path
paths = [Path('verification/suite_registry.json'), *Path('verification/vectors').rglob('*.json')]
for path in paths:
    json.loads(path.read_text(encoding='utf-8'))
print(f'JSON parsing: PASS ({len(paths)} files)')
PY

# Check the normalized-event schema itself (requires the jsonschema package).
python3 - <<'PY'
import json
from pathlib import Path
from jsonschema import Draft202012Validator
schema = json.loads(Path('verification/schemas/normalized_event_v1.schema.json').read_text())
Draft202012Validator.check_schema(schema)
print('Normalized-event JSON Schema: PASS')
PY

# Validate DOT sources and regenerate corresponding SVG files.
for f in diagrams/*.dot; do
  dot -Tsvg "$f" -o "${f%.dot}.svg" || exit 1
done

# Validate all generated/check-in SVG XML and whitespace integrity.
python3 - <<'PY'
import xml.etree.ElementTree as ET
from pathlib import Path
files = sorted(Path('diagrams').glob('*.svg'))
for path in files:
    ET.parse(path)
print(f'SVG XML parsing: PASS ({len(files)} files)')
PY

git diff --check
```

If Graphviz is missing, install it with `sudo apt install graphviz`. If `jsonschema` is missing, install it into your Python environment with `python3 -m pip install jsonschema`; this dependency is only needed for the optional schema meta-validation command, not for the four-suite regression.

## 5. Review and stage the replacement

```bash
git status --short
git diff --stat

git add -A
git diff --cached --check
git diff --cached --stat
```

Review the staged file list before committing. Python bytecode/cache directories are ignored by `.gitignore`.

## 6. Recommended commit

Commit subject:

```text
Freeze six-operation book-only event contract
```

Full commit command:

```bash
git commit \
  -m "Freeze six-operation book-only event contract" \
  -m "Restrict the normalized FPGA event profile to ADD, EXECUTE, EXECUTE_WITH_PRICE, CANCEL, DELETE and REPLACE. Reject unsupported normalized event codes, require execution_price, match_number and event_flags to be zero, and enforce the zero-extended 48-bit ITCH timestamp boundary while preserving the 465-bit logical payload and 59-byte canonical serialization." \
  -m "Align the protocol, system requirements, software, hardware, data-flow, order-book, ARM-FPGA interface and verification documents. Remove trade-statistics, Match Number ledger, trade-reversal and trade-contribution functionality from the project roadmap. Add the normalized-event JSON Schema and PROT-009/PROT-010 coverage; correct the staging-slot and DMA-batch fixtures; extend the Python reference-model tests." \
  -m "Host-side verification: GV 7/7, NT 7/7, PROT 10/10 and REF 57/57 passed. No RTL, Vivado, DMA integration or board-level verification is claimed."
```

After committing:

```bash
git status --short
git log -1 --oneline
```

The working tree should be clean. Push only when you are ready to publish the commit:

```bash
git push
```
