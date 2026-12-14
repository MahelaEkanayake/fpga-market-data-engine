# Repository Package Manifest

**Package:** FPGA-Accelerated Real-Time Financial Market-Data Processing Engine
**Baseline date:** 14 December 2026
**Target platform:** Digilent Arty Z7-20 / Zynq-7020 (`XC7Z020-1CLG400C`)
**Purpose:** Coordinated engineering documentation, Python reference software and host-side verification baseline.

## 1. Package contents

### Project and documentation

- `README.md` — project overview, architecture boundaries, project status and navigation.
- `docs/README.md` — documentation index, reading order and ownership.
- `docs/requirements/system_requirements.md` — system objectives, functional requirements, capacities and constraints.
- `docs/protocol/market_data_protocol.md` — ITCH/MoldUDP64 semantics and normalized-event contract.
- `docs/architecture/` — hardware, software, data-flow, order-book and ARM–FPGA interface design documents.
- `docs/performance/performance_report.md` — measurement methodology; no measured FPGA performance is claimed.
- `docs/verification/verification_plan.md` — verification levels, test catalogues and M0/M1 acceptance criteria.
- `docs/verification/m0_progress_dashboard.md` — current milestone status and most recent unified regression summary.
- `docs/verification/m0_1_event_traceability.md` — normalized-event field-to-implementation and field-to-test matrix.
- `docs/verification/m0_3_reference_model.md` — reference-model design and implementation scope.
- `docs/verification/m0_3_1_reference_model_audit.md` — architecture audit, REF traceability updates and corrective actions.

### Diagrams

Eighteen diagrams are stored at repository-root `diagrams/`. Each has an editable Graphviz `.dot` source and a rendered `.svg`. The catalogue and regeneration notes are in `diagrams/README.md`.

### Software

- `software/python/event_serializer.py` — field-width-safe low-level 465-bit packer/59-byte serializer plus separate six-operation semantic validation and validated serialization.
- `software/reference_engine/` — independent Python order-book reference implementation, architecture notes and API documentation.

### Verification

- `verification/suite_registry.json` — authoritative registry for the active regression suites and their evidence ownership.
- `verification/schemas/normalized_event_v1.schema.json` — Draft 2020-12 schema for the six-operation normalized book-event profile.
- `verification/python/run_m0_regression.py` — unified registry-driven runner for GV, GEN, NT, PROT and REF.
- `verification/python/vector_generation/` — deterministic SHA-256-counter generator, M0.2 field/profile checker and usage notes.
- `verification/vectors/README.md` and `verification/vectors/generated_vectors/README.md` — vector ownership/versioning catalogue.
- `verification/vectors/generated_vectors/normalized_event_v1/` — versioned 60-event generated corpus (10 per supported operation).
- `requirements-dev.txt` — host-side JSON Schema test dependency.
- `verification/python/golden_vector_tests/` — seven canonical serializer golden vectors and their runner.
- `verification/python/negative_tests/` — seven invalid-input cases and their runner.
- `verification/python/protocol_tests/` — thirteen protocol/reference test scripts and their runner, including the 30-case event-specific negative matrix PROT-011 and metadata boundary/field-preservation checks PROT-012 and automated JSON Schema fixture regression PROT-013.
- `verification/python/reference_model_tests/` — independent order-book reference-model unit tests and runner; includes `test_m03_directed_coverage.py` for FIFO endpoints, best-price promotion, model-field boundaries, invalid REPLACE fields, unsupported event codes and per-event snapshots.
- `verification/vectors/` — version-controlled golden, negative, protocol and reference-model vector directories.
- `verification/reports/m02_vector_generation.md` — M0.2 generated-vector verification report.
- `verification/reports/m0_repository_audit_20261214.md` — current archive audit findings, corrective actions and provenance limitations.
- `verification/reports/` — detailed serializer/input-validation/protocol report and generated execution evidence (including `evidence/prot013_schema_mutation.log` for the PROT-013 targeted schema-mutation audit).

## 2. Active Python regression suites

| Suite | Evidence unit | Latest recorded result | Verification scope |
|---|---|---:|---|
| GV | Golden vectors | 7/7 passed | Python canonical serializer output |
| GEN | Generated vectors / field checks | 60/60 event-profile records plus unique-ID, source-sequence and field/profile checks passed | Deterministic generation, schema/oracle/serializer agreement and field boundaries |
| NT | Negative cases | 7/7 passed | Python input validation and rejection |
| PROT | Test scripts | 13/13 passed | Python normalized-event, transport-reference and JSON Schema fixture checks |
| REF | Directed unit tests | 68/68 passed | Independent Python displayed-order-book model |

The reporting units differ; these results must not be combined as though they were individual assertions. The unified command reruns all five suites and writes a fresh combined log. The most recent run in a user's working copy is the authoritative execution evidence, not the baseline counts in this manifest.

## 3. Current engineering status and limitations

The Python-side implementation includes the serializer, protocol/reference checks and an independent displayed-order-book reference engine. The reference engine's current scope is the six book-changing operations: `ADD`, `EXECUTE`, `EXECUTE_WITH_PRICE`, `CANCEL`, `DELETE` and `REPLACE`.

M0 remains OPEN. M0.1 contract review is accepted at the host-side specification/Python level; M0.2 implementation and source-export regression are recorded, but commit-bound acceptance remains open pending reconciliation of the archived Git HEAD/log digest with the separately supplied local `main` transcript and a rerun on the exact current branch; PROT-013 schema regression checks 89 PROT instances plus seven NT negative inputs, with each NT input asserting its intended schema validator/property; PROT-011 covers the six-operation event-specific negative matrix, PROT-008 exercises the configured session API, and PROT-012 covers metadata boundaries and canonical field extraction. M0.3 has a working core and 68-test directed evidence. REF-013 still has additional invariant-checker edge cases to cover; versioned JSON semantic vectors and deterministic randomized replay remain outstanding. M0.4 shared C/SystemVerilog interface definitions are planned. M0.5 regression automation is implemented in core form and requires final acceptance review.

This package does not claim an RTL implementation, SystemVerilog testbench, Vivado block design, synthesis/implementation result, timing closure, AXI DMA operation, board-level transfer, live-feed recovery or measured FPGA performance. The repository intentionally does not invent hardware source files that are not present in the supplied source repository.

## 4. Package and Git handling

Install the host-side development dependency in a virtual environment before running the regression:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements-dev.txt
```


The downloadable source package excludes `.git/`, Python bytecode/cache directories and temporary files. This preserves the user's existing Git history when the package is overlaid onto the current working repository. Do not replace or delete the existing `.git` directory.

The package's evidence logs are generated host-side evidence; rerun the unified regression after installation in the user's working Git repository so Git provenance reflects that repository.

## 5. Validation performed for this package

The package is expected to pass the following checks in the target repository environment:

- Five-suite Python regression: GV, GEN, NT, PROT and REF.
- Deterministic M0.2 generation check and 60-event corpus validation.
- Python syntax compilation for repository `.py` files.
- JSON parsing for every file under `verification/vectors/` and `verification/suite_registry.json`.
- Graphviz parsing/rendering for every `.dot` source.
- XML parsing for every checked-in `.svg`.
- Archive integrity check for the generated ZIP.

These host-side checks do not substitute for RTL simulation, Vivado implementation, DMA integration or physical-board acceptance.
