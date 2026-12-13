# Repository Update, Verification and Commit Instructions

**Cleaned baseline:** 13 December 2026  
**Input Git revision:** `8391d0855c55971513de63290c3d6901462b1e44`  
**Preserved design baseline:** 465-bit logical event, 59-byte canonical image, 256-bit two-beat AXI4-Stream framing, 64-byte staging-slot proposal, six book operations, 1,024-entry DDR order/price pools and two 2,048-entry BRAM bucket tables.

This ZIP is a working-tree update and excludes `.git`. Preserve the `.git` directory in your existing checkout when applying it.

## 1. Ubuntu dependencies

```bash
sudo apt update
sudo apt install python3 graphviz python3-jsonschema rsync unzip
```

## 2. Verify and extract the package

```bash
cd ~/Downloads
sha256sum -c fpga-market-data-engine-cleaned.zip.sha256
unzip -tq fpga-market-data-engine-cleaned.zip
rm -rf /tmp/fpga-market-data-engine-cleaned
mkdir -p /tmp/fpga-market-data-engine-cleaned
unzip -q fpga-market-data-engine-cleaned.zip -d /tmp/fpga-market-data-engine-cleaned
```

## 3. Back up and replace your checkout

```bash
cd ~/Desktop
BACKUP="fpga-market-data-engine.backup-$(date +%Y%m%d-%H%M%S)"
cp -a fpga-market-data-engine "$BACKUP"
rsync -a --delete --exclude='.git/' \
  /tmp/fpga-market-data-engine-cleaned/fpga-market-data-engine/ \
  ~/Desktop/fpga-market-data-engine/
```

The `--exclude='.git/'` option preserves your local Git history and branch configuration. Do not delete your existing repository before taking the backup.

## 4. Run verification from the repository root

```bash
cd ~/Desktop/fpga-market-data-engine
python3 -m compileall -q software verification/python
python3 verification/python/run_m0_regression.py --timeout 120

# Parse suite registry and every JSON vector
python3 - <<'PY'
import json
from pathlib import Path
paths = [Path('verification/suite_registry.json'), *Path('verification/vectors').rglob('*.json')]
for path in paths:
    json.loads(path.read_text(encoding='utf-8'))
print(f'JSON parsing: PASS ({len(paths)} files)')
PY

# Validate the Draft 2020-12 schema itself
python3 - <<'PY'
import json
from pathlib import Path
from jsonschema import Draft202012Validator
schema = json.loads(Path('verification/schemas/normalized_event_v1.schema.json').read_text(encoding='utf-8'))
Draft202012Validator.check_schema(schema)
print('Normalized-event JSON Schema meta-validation: PASS')
PY

# Regenerate SVGs from DOT sources
for f in diagrams/*.dot; do dot -Tsvg "$f" -o "${f%.dot}.svg" || exit 1; done

# Parse all rendered SVGs
python3 - <<'PY'
import xml.etree.ElementTree as ET
from pathlib import Path
files = sorted(Path('diagrams').glob('*.svg'))
for path in files:
    ET.parse(path)
print(f'SVG XML parsing: PASS ({len(files)} files)')
PY

git diff --check
git status --short
git diff --stat
```

Expected active host-side regression baseline: **GV 7/7, NT 7/7, PROT 11/11 scripts, REF 57/57**. Suite counts use different units and must not be summed. These are Python/host-side results only; they do not claim RTL, Vivado, DMA integration, timing closure or board-level verification.

The schema command validates the Draft 2020-12 schema structure. Full per-fixture JSON Schema triad coverage remains an M0.1 closeout item and is not claimed by the current registered regression.

## 5. Review and commit the cleanup

Review before staging:

```bash
git diff --check
git status --short
git diff --stat
git diff -- docs/requirements/system_requirements.md docs/protocol/market_data_protocol.md
```

### Commit 1 — normative specification and architecture alignment

```bash
git add \
  docs/requirements/system_requirements.md \
  docs/protocol/market_data_protocol.md \
  docs/architecture/arm_fpga_interface.md \
  docs/architecture/hardware_architecture.md \
  docs/architecture/software_architecture.md \
  docs/architecture/data_flow.md \
  docs/architecture/order_book_design.md \
  software/reference_engine/ARCHITECTURE.md \
  diagrams/01_system_context.dot diagrams/01_system_context.svg \
  diagrams/03_ps_pl_hardware.dot diagrams/03_ps_pl_hardware.svg

git diff --cached --check
git diff --cached --stat

git commit \
  -m "Reconcile six-operation system and interface contracts" \
  -m "Correct the 465-bit payload padding description, six-operation event inventory, STATUS register map and ARM/PL validity ownership. Align deterministic pre-mutation semantic rejection with the reference model while retaining fail-stop invalidation for capacity, internal-consistency and memory faults." \
  -m "Make AXI4-Lite coherent progress/status snapshots the initial PL-to-ARM status path; move bulk S2MM status export outside the initial baseline. Remove obsolete ledger/report dependencies and clarify source ITCH messages that are sequence-accounted and skipped. Preserve the payload, canonical image, stream framing and selected memory capacities."
```

### Commit 2 — verification, diagrams and repository metadata

```bash
git add \
  docs/verification/verification_plan.md \
  docs/verification/m0_progress_dashboard.md \
  docs/verification/m0_1_event_traceability.md \
  docs/README.md README.md PACKAGE_MANIFEST.md UPDATE_INSTRUCTIONS.md \
  docs/performance/performance_report.md \
  verification/python/run_m0_regression.py \
  verification/python/protocol_tests/run_all_prot_tests.py \
  verification/reports \
  diagrams/02_data_flow.dot diagrams/02_data_flow.svg \
  diagrams/10_software_architecture.dot diagrams/10_software_architecture.svg \
  diagrams/13_dma_buffer_ownership.dot diagrams/13_dma_buffer_ownership.svg \
  diagrams/14_control_lifecycle.dot diagrams/14_control_lifecycle.svg \
  diagrams/15_status_snapshot.dot diagrams/15_status_snapshot.svg \
  diagrams/18_test_traceability.dot diagrams/18_test_traceability.svg

git diff --cached --check
git diff --cached --stat

git commit \
  -m "Align verification evidence and repository documentation" \
  -m "Correct PROT-002 vector count and PROT-003 scope, report suite outcomes without adding unlike coverage units, and include normalized-event schemas in the source manifest while excluding the runner-mutated progress dashboard." \
  -m "Synchronize document versions, revision histories, milestone namespaces, directory trees and test-traceability diagrams. Add reproducible repository replacement, verification and commit instructions."
```

If other intended files remain modified after these commits, review and commit them separately. Do not stage an unreviewed working tree blindly.

The current archive registers **11 PROT scripts (PROT-001 through PROT-011)**. It does not contain PROT-012. The schema command above validates the schema definition itself; automated schema validation of every fixture through a three-layer schema/oracle/production triad remains open in M0.1, along with configured runtime-session API and metadata boundary/round-trip coverage. Do not mark M0.1 complete based on this cleanup.

## 6. Final Git checks

```bash
git status --short
git log -2 --oneline
git push
```

Keep the backup until you have rerun the regression in your own checkout and confirmed the expected commit history.
