# Repository Package Manifest

**Package:** FPGA-Accelerated Real-Time Financial Market-Data Processing Engine<br>
**Baseline date:** 15 December 2026<br>
**Target platform:** Digilent Arty Z7-20 / Zynq-7020 (`XC7Z020-1CLG400C`)<br>
**Purpose:** Coordinated engineering documentation, Python reference software and host-side verification baseline.

## 1. Package contents

### Project and documentation

- `README.md` — project overview, architecture boundaries, status and navigation.
- `docs/README.md` — documentation index and ownership.
- `docs/requirements/system_requirements.md` — system objectives, functional requirements, capacities and constraints.
- `docs/protocol/market_data_protocol.md` — ITCH/MoldUDP64 semantics and normalized-event contract.
- `docs/architecture/` — hardware, software, data-flow, order-book and ARM–FPGA interface designs.
- `docs/performance/performance_report.md` — measurement methodology; no measured FPGA performance is claimed.
- `docs/verification/verification_plan.md` — verification levels, test catalogues and M0/M1 acceptance criteria.
- `docs/verification/m0_progress_dashboard.md` — current milestone status and latest unified regression summary.
- `docs/verification/m0_1_event_traceability.md` — normalized-event field-to-implementation/test matrix.
- `docs/verification/m0_3_reference_model.md` — reference-model architecture and semantics.
- `docs/verification/m0_3_reference_model_requirements.md` — REF-001 through REF-015 requirement-to-evidence matrix.
- `docs/verification/m0_3_acceptance_review.md` — formal M0.3.5 traceability review, M0.3.6 Python-layer acceptance decision and scope boundaries.
- `docs/verification/m0_3_semantic_vectors.md` — M0.3.3 semantic-vector format, scenarios and execution commands.
- `docs/verification/m0_3_randomized_replay.md` — M0.3.4 deterministic algorithm, frozen corpus, generator/replay separation and acceptance evidence.
- `docs/verification/verification_id_master_index.md` — human-readable index for PROT/INV/REF identifiers and direct links to JSON catalogues and tests.
- `docs/verification/repository_consistency_audit.md` — disposition of the independent cross-repository audit, corrected findings and explicitly open IF-16 decision.

### Diagrams

Eighteen diagrams are stored at repository-root `diagrams/`. Each has an editable Graphviz `.dot` source and a rendered `.svg`.

### Software

- `software/python/event_serializer.py` — fixed-width 465-bit packer and 59-byte serializer, with semantic validation.
- `software/reference_engine/` — independent Python order-book reference implementation, architecture notes and API documentation.
- `requirements-dev.txt` — host-side JSON Schema dependency.

### Verification

- `verification/suite_registry.json` — authoritative registry for active suites and evidence ownership.
- `verification/schemas/normalized_event_v1.schema.json` — Draft 2020-12 normalized-event profile schema.
- `verification/schemas/semantic_order_book_v1.schema.json` — Draft 2020-12 stateful semantic-vector schema.
- `verification/schemas/randomized_order_book_v1.schema.json` — Draft 2020-12 randomized replay corpus schema.
- `verification/schemas/traceability_catalog_v1.schema.json`, `verification_id_master_index_v1.schema.json` and `prot013_schema_regression_manifest_v1.schema.json` — Draft 2020-12 traceability and fixture-manifest schemas.
- `verification/traceability/README.md` — explains catalogue ownership, JSON case semantics, status meaning and the safe update procedure.
- `verification/traceability/` — machine-readable PROT-001..013, INV-001..020 and REF-001..015 catalogues, master index and PROT-013 fixture manifest.
- `verification/python/run_m0_regression.py` — unified registry-driven regression runner.
- `verification/python/vector_generation/` — deterministic M0.2 generator and normalized-event profile checks.
- `verification/python/golden_vector_tests/` — canonical serializer golden-vector tests.
- `verification/python/negative_tests/` — invalid-input tests.
- `verification/python/protocol_tests/` — thirteen protocol/reference test scripts, including PROT-011 through PROT-013.
- `verification/python/reference_model_tests/` — directed order-book reference-model unit tests.
- `verification/python/semantic_vectors/` — versioned stateful semantic-vector runner.
- `verification/python/randomized_replay/` — SHA-256 counter stream, deterministic corpus generator and frozen-corpus replay runner.
- `verification/python/traceability/` — TRACE catalogue/path/method validation, declarative invariant corruption execution and generated Markdown master-index renderer/checker.
- `verification/vectors/generated_vectors/normalized_event_v1/` — versioned 60-record M0.2 normalized-event-profile corpus.
- `verification/vectors/reference_model_vectors/` — versioned semantic and randomized order-book vectors with per-event expected outputs and complete snapshots.
- `verification/reports/m02_vector_generation.md` — M0.2 generator and normalized-event-profile verification record.
- `verification/reports/evidence/` — generated suite and unified regression evidence, including RND replay details.

## 2. Active Python regression suites

| Suite | Evidence unit | Current package result | Verification scope |
|---|---|---:|---|
| GV | Golden vectors | 7/7 passed | Python canonical serializer output |
| GEN | Generated vectors / field checks | 60 records and field/profile checks passed | Deterministic generation, schema/oracle/serializer agreement and field boundaries |
| NT | Negative cases | 7/7 passed | Python input validation and rejection |
| PROT | Test scripts | 13/13 passed | Python normalized-event, transport-reference and schema fixture checks |
| REF | Directed unit tests | 78/78 passed | Independent Python displayed-order-book model |
| SEM | Stateful semantic vectors | 4 vectors / 30 checkpoints | Fixed scenario inventory, operation/result/error distribution, versioned ordered events and complete snapshot comparison |
| RND | Deterministic randomized replay | 3 vectors / 11,100 events / 12 checkpoints | Versioned SHA-256 counter stream, byte-identical corpus regeneration, per-event invariants/results/errors/state digests and complete snapshots |
| TRACE | Verification ID traceability | 48 identifier entries / 20 invariant cases | Schema validation, exact ID inventory, test/method/vector/case-catalogue/evidence links, generated-index consistency and declarative corruption execution |

Evidence units differ and must not be combined as a single assertion count. The unified command reruns all eight active suites: GV, GEN, NT, PROT, REF, SEM, RND and TRACE. The latest clean Git checkout execution is the authoritative commit-bound record.

## 3. Current engineering status and limitations

- M0.1 event-contract review is accepted at the host-side specification/Python level.
- M0.2 is passed and accepted: the source implementation is committed, the six-suite regression passed from a clean checkout with the source commit recorded as Git HEAD, and refreshed evidence is committed separately.
- M0.3 is accepted at the Python verification layer: 78 directed reference-model tests, four semantic vectors with 30 complete checkpoints, M0.3.4 randomized replay with three fixed seeded streams (11,100 events) and 12 complete snapshots, and M0.3.5 machine-readable traceability for 48 PROT/INV/REF identifiers. TRACE executes all 20 JSON-defined invariant corruption cases. IF-16 (the hardware SPREAD register representation) remains deliberately open; it does not block the Python logical-spread model. See `docs/verification/m0_3_acceptance_review.md` for the formal acceptance record. M0.4 remains planned; M0.5 acceptance remains open.
- M0.4 shared C/SystemVerilog definitions are planned.
- M0.5 regression automation is implemented in core form; final acceptance review remains open.

This package does not claim RTL implementation, SystemVerilog testbench execution, Vivado implementation, synthesis, timing closure, AXI DMA operation, board-level transfer, live-feed recovery or measured FPGA performance.

## 4. Package and Git handling

The maintained repository contains Git history in normal checkouts. The M0.3 finalization ZIP intentionally excludes `.git/` so it can be overlaid onto the existing checkout without replacing its branch history or `origin` configuration; it also excludes `.venv/`, Python bytecode/cache directories and temporary files. Create a fresh local virtual environment after extraction and install the declared host-side dependency with `python -m pip install -r requirements-dev.txt`. Never commit or distribute a machine-specific `.venv/`.

M0.2 and M0.3 Python-layer acceptance are complete. When verification-relevant source or documentation inputs change, commit those changes first, run the complete unified regression from the clean checkout, verify that the log records the source commit and a clean pre-run working tree, then commit refreshed evidence separately.

## 5. Validation commands

```bash
python3 -m compileall -q software verification/python
python3 verification/python/vector_generation/generate_m02_vectors.py --check
python3 verification/python/randomized_replay/generate_randomized_replay.py --check
python3 verification/python/traceability/render_master_index.py --check
python3 verification/python/traceability/run_traceability.py
for f in diagrams/*.dot; do dot -Tsvg "$f" >/dev/null; done
python3 verification/python/run_m0_regression.py --timeout 240
```

These host-side checks do not substitute for RTL simulation, Vivado implementation, DMA integration or physical-board acceptance.
