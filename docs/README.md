# Engineering Documentation

This directory contains the engineering documentation for the **FPGA-Accelerated Real-Time Financial Market Data Processing Engine**.

- **Documentation baseline:** 15 December 2026
- **Target platform:** Digilent Arty Z7-20 / Zynq-7020 (`XC7Z020-1CLG400C`)
- **RTL language:** SystemVerilog

---

## Repository layout

```text
repository-root/
├── README.md
├── PACKAGE_MANIFEST.md
├── requirements-dev.txt
├── diagrams/                         # root-level SVG and editable DOT sources
│   ├── README.md
│   ├── 01_system_context.svg/.dot
│   ├── ...
│   └── 18_test_traceability.svg/.dot
├── docs/
│   ├── README.md
│   ├── requirements/system_requirements.md
│   ├── protocol/market_data_protocol.md
│   ├── architecture/
│   │   ├── hardware_architecture.md
│   │   ├── software_architecture.md
│   │   ├── data_flow.md
│   │   ├── order_book_design.md
│   │   ├── arm_fpga_interface.md
│   │   └── decisions/README.md
│   ├── performance/performance_report.md
│   └── verification/
│       ├── verification_plan.md
│       ├── m0_1_event_traceability.md
│       ├── m0_progress_dashboard.md
│       ├── m0_3_reference_model.md
│       ├── m0_3_reference_model_requirements.md
│       ├── m0_3_semantic_vectors.md
│       ├── m0_3_randomized_replay.md
│       └── verification_id_master_index.md
├── software/
│   ├── python/event_serializer.py
│   └── reference_engine/            # independent Python order-book oracle
│       ├── README.md
│       ├── ARCHITECTURE.md
│       ├── events.py
│       ├── model.py
│       └── invariants.py
├── .gitignore
└── verification/
    ├── schemas/
    │   ├── README.md
    │   ├── normalized_event_v1.schema.json
    │   ├── semantic_order_book_v1.schema.json
    │   ├── randomized_order_book_v1.schema.json
    │   ├── traceability_catalog_v1.schema.json
    │   ├── verification_id_master_index_v1.schema.json
    │   └── prot013_schema_regression_manifest_v1.schema.json
    ├── suite_registry.json
    ├── traceability/
    │   ├── README.md
    │   ├── protocol_requirements_v1.json
    │   ├── invariant_cases_v1.json
    │   ├── reference_requirements_v1.json
    │   ├── verification_id_master_index_v1.json
    │   └── prot013_schema_regression_manifest_v1.json
    ├── python/run_m0_regression.py
    ├── python/traceability/
    ├── python/{vector_generation,golden_vector_tests,negative_tests,protocol_tests,reference_model_tests,semantic_vectors,randomized_replay,traceability}/
    ├── vectors/
    │   ├── README.md
    │   └── {golden_vectors,negative_test_vectors,protocol_test_vectors,generated_vectors,reference_model_vectors}/
    └── reports/
        ├── evidence/
        ├── m02_vector_generation.md
        └── m0_serializer_verification.md
```

## 1. Requirements

| Document | Version | Status |
|---|---:|---|
| [System Requirements](requirements/system_requirements.md) | 0.11 | Architecture baseline established; M0.1 and M0.2 accepted at the host-side level; M0.3.1–M0.3.5 implemented at the Python level; M0.3.5 acceptance review, M0.3.6 final acceptance, M0.5 acceptance and hardware implementation remain pending |

The SRD owns system scope, external behaviour, functional/software requirements, capacities, validity, reset/recovery requirements and provisional performance objectives.

## 2. Protocol

| Document | Version | Status |
|---|---:|---|
| [Market Data Protocol](protocol/market_data_protocol.md) | 1.3 | ITCH/MoldUDP64 semantics and normalized-event contract specified; provider-specific recovery and implementation verification remain open |

The protocol document owns external feed semantics, message mapping, the 465-bit normalized-event payload, canonical serialization, AXI4-Stream framing and progress semantics.

## 3. Architecture and Design

| Document | Version | Status | Authority |
|---|---:|---|---|
| [Hardware Architecture](architecture/hardware_architecture.md) | 0.10 | Design draft; Vivado integration and validation pending | Zynq platform, PS/PL partition, AXI/DMA, DDR3/BRAM, clock/reset and hardware topology |
| [Software Architecture](architecture/software_architecture.md) | 0.6 | Initial ARM software design; runtime and network-stack choices partly open | ARM modules, feed processing, execution model, buffer ownership, DMA/control software and recovery coordination |
| [Data Flow Design](architecture/data_flow.md) | 0.7 | End-to-end data-flow draft; system integration pending | Cross-component event movement, startup, backpressure, validity, recovery, reset and lifecycle |
| [Order Book Design](architecture/order_book_design.md) | 0.7 | Detailed PL design; RTL verification pending | Internal records, hashes, queues/lists, forwarding, event semantics, publication/retirement and invariants |
| [ARM–FPGA Interface](architecture/arm_fpga_interface.md) | 0.5 | Proposed ABI; RTL/Vivado implementation pending; optional future S2MM status-export ABI is outside the initial baseline | Register map, command/status semantics, snapshots, DMA ownership, progress identity, interrupt classes and recovery handshake |

### Architecture diagrams

See the [root-level diagram catalogue](../diagrams/README.md). All 18 diagrams are stored directly in the repository-root `diagrams/` directory, each as an SVG and editable Graphviz `.dot` source.

### Architecture boundaries

- The **hardware architecture** owns physical PS/PL connectivity and memory topology.
- The **software architecture** owns ARM-side software responsibilities and platform/runtime decisions.
- The **data-flow design** owns cross-component lifecycle and flow sequencing.
- The **order-book design** owns PL internal data structures and update/commit rules.
- The **ARM–FPGA interface specification** owns the software-visible register ABI, command/status semantics, buffer contract and snapshots; optional future S2MM status export is separately gated.
- The **market-data protocol** owns external feed semantics and normalized-event encoding.

## 4. Verification

| Document | Version / status | Purpose |
|---|---|---|
| [Verification Plan](verification/verification_plan.md) | 0.21 | Verification authority; M0.1/M0.2 accepted; M0.3 implementation complete through M0.3.5 with formal review pending; M0.3.6 and M0.5 acceptance open |
| [M0 Progress Dashboard](verification/m0_progress_dashboard.md) | Current | Authoritative milestone status and latest run evidence pointers |
| [M0.1 Event Traceability](verification/m0_1_event_traceability.md) | Accepted | Six-operation normalized-event field-to-implementation/test traceability |
| [M0.3 Reference Model](verification/m0_3_reference_model.md) | Current | Python oracle architecture, behaviour and verification boundary |
| [M0.3 Reference-Model Requirements](verification/m0_3_reference_model_requirements.md) | Current | REF-001..REF-015 requirement-to-evidence matrix |
| [M0.3 Semantic Vectors](verification/m0_3_semantic_vectors.md) | 1.0.0 | Four directed scenarios and 30 complete state checkpoints; SEM suite |
| [M0.3.4 Randomized Replay](verification/m0_3_randomized_replay.md) | 1.0.0 | Three fixed seeded streams; 11,100 frozen events; 12 full checkpoints; RND suite |
| [Verification ID Master Index](verification/verification_id_master_index.md) | v1 | Machine-readable PROT/INV/REF catalogues; TRACE suite and JSON-defined invariant cases |
| [Repository Consistency Audit](verification/repository_consistency_audit.md) | 15 Dec 2026 | Disposition of cross-document, diagram, traceability and repository-hygiene findings; IF-16 remains open |

The plan defines verification levels, golden vectors, Python reference-model comparison, RTL assertions, AXI/DDR and DMA testing, six-operation functional coverage, software tests, fault injection, board acceptance gates and evidence recording. M0.1 and M0.2 are accepted at the host-side contract/tooling level; M0.3.1–M0.3.5 are implemented at the Python level; M0.3.5 formal review, M0.3.6 final acceptance and M0.5 acceptance remain open. The normalized-event schema defines the event field and profile contract; the semantic and randomized order-book schemas define the versioned stateful replay formats. Existing subsystem-specific requirements in `order_book_design.md` and `arm_fpga_interface.md` remain authoritative for their detailed checks.

The machine-readable PROT/INV/REF catalogues are under `../verification/traceability/`; the human-readable [`verification_id_master_index.md`](verification/verification_id_master_index.md) is generated from them and checked by TRACE. The REF-013 entry links directly to the 20 JSON-defined INV corruption cases, and TRACE checks those case-catalogue selectors. The independent Python order-book reference model is implemented under `../software/reference_engine/`. Its directed regression contains 77 tests and is registered as REF. The first semantic-vector set contains four scenarios and 30 complete per-event checkpoints and is registered as SEM. M0.3.4 deterministic randomized replay is registered as RND: three fixed seeded streams, 11,100 events, per-event invariants/results/digests and 12 complete snapshots. M0.3.5 machine-readable PROT/INV/REF traceability is implemented and registered as TRACE; M0.3.5 acceptance review and M0.3.6 final acceptance remain open.

## 5. Performance Analysis

| Document | Version | Status |
|---|---:|---|
| [Performance Report](performance/performance_report.md) | 0.1 | Measurement framework documented; no hardware performance results have been measured or claimed |

The report provides measurement definitions, workload controls, evidence requirements and result tables. The initial 100 MHz / 1 million events/s and stretch 200 MHz / 10 million events/s values remain provisional targets from the SRD, not measured results.

## 6. Documentation Authority

| Concern | Authoritative document |
|---|---|
| Project scope and requirements | System Requirements |
| ITCH/MoldUDP64 and normalized-event contract | Market Data Protocol |
| PS/PL topology, AXI/DMA, memory, clocks and reset | Hardware Architecture |
| ARM-side software modules and runtime choices | Software Architecture |
| End-to-end data flow and lifecycle | Data Flow Design |
| PL data structures and event-state invariants | Order Book Design |
| Software/RTL ABI and register-level contract | ARM–FPGA Interface |
| Test methodology, test IDs and acceptance evidence | Verification Plan |
| Measured performance | Performance Report |

When a shared contract changes, update its authority document first, then update dependent documents, test oracles and revision histories.

## 7. Documentation Conventions

- Requirements describe what the system must achieve.
- Protocol specifications define feed semantics and data contracts.
- Architecture documents define component responsibilities and system organization.
- Detailed design documents define data structures and implementation rules.
- Verification documents define how correctness is demonstrated.
- Performance documents contain measured evidence, not design targets.

Use **selected**, **proposed**, **provisional**, **open**, **implemented**, **verified** and **blocked** consistently. Do not describe a proposed path or an unmeasured target as implemented or verified.

## 8. Recommended Reading Order

1. System Requirements
2. Market Data Protocol
3. Hardware Architecture
4. Software Architecture
5. Data Flow Design
6. Order Book Design
7. ARM–FPGA Interface specification
8. Verification Plan
9. Performance Report

## 9. Local Setup and Verification

Run these commands from the repository root. The virtual environment is machine-local and is excluded by `.gitignore`. On Ubuntu, install `python3-venv` if the `venv` module is unavailable; if a newly created environment has no `pip` module, run `python -m ensurepip --upgrade` before installing dependencies.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements-dev.txt
```

Run the read-only deterministic-corpus check and the complete registered host-side regression:

```bash
python verification/python/vector_generation/generate_m02_vectors.py --check
python -m compileall -q software verification/python
python verification/python/run_m0_regression.py --timeout 180
```

The eight-suite unified regression (GV, GEN, NT, PROT, REF, SEM, RND and TRACE) refreshes the suite evidence logs and the generated results block in `m0_progress_dashboard.md`. For commit-bound evidence, commit verification-relevant source changes first and start the regression with a clean Git working tree. The combined log records the source `HEAD`, pre-run Git state, Python environment, suite outcomes and source-manifest hash.

These checks cover only the registered host-side Python/schema/reference suites. They do not run RTL simulation, Vivado implementation, DMA integration or physical-board tests.

## M0 verification references

- [`verification/m0_1_event_traceability.md`](verification/m0_1_event_traceability.md) — M0.1 normalized-event field and test traceability.
- [`verification/m0_3_reference_model_requirements.md`](verification/m0_3_reference_model_requirements.md) — REF-001 through REF-015 requirement-to-evidence matrix.
- [`verification/m0_3_randomized_replay.md`](verification/m0_3_randomized_replay.md) — M0.3.4 deterministic algorithm, fixed seeds, frozen corpus, replay procedure and acceptance evidence.
- [`verification/verification_id_master_index.md`](verification/verification_id_master_index.md) — PROT/INV/REF master index and direct links to machine-readable catalogues, test methods and vector sets.
- [`verification/m0_3_semantic_vectors.md`](verification/m0_3_semantic_vectors.md) — versioned stateful event-vector format and execution procedure.
