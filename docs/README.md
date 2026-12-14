# Engineering Documentation

This directory contains the engineering documentation for the **FPGA-Accelerated Real-Time Financial Market Data Processing Engine**.

- **Documentation baseline:** 14 December 2026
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
│       └── m0_3_semantic_vectors.md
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
    │   └── normalized_event_v1.schema.json
    ├── suite_registry.json
    ├── python/run_m0_regression.py
    ├── python/{vector_generation,golden_vector_tests,negative_tests,protocol_tests,reference_model_tests,semantic_vectors}/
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
| [System Requirements](requirements/system_requirements.md) | 0.9 | Architecture baseline established; M0.1/M0.2 host-side work accepted; M0 overall closeout and system implementation remain pending |

The SRD owns system scope, external behaviour, functional/software requirements, capacities, validity, reset/recovery requirements and provisional performance objectives.

## 2. Protocol

| Document | Version | Status |
|---|---:|---|
| [Market Data Protocol](protocol/market_data_protocol.md) | 1.2 | ITCH/MoldUDP64 semantics and normalized-event contract specified; provider-specific recovery and implementation verification remain open |

The protocol document owns external feed semantics, message mapping, the 465-bit normalized-event payload, canonical serialization, AXI4-Stream framing and progress semantics.

## 3. Architecture and Design

| Document | Version | Status | Authority |
|---|---:|---|---|
| [Hardware Architecture](architecture/hardware_architecture.md) | 0.9 | Design draft; Vivado integration and validation pending | Zynq platform, PS/PL partition, AXI/DMA, DDR3/BRAM, clock/reset and hardware topology |
| [Software Architecture](architecture/software_architecture.md) | 0.5 | Initial ARM software design; runtime and network-stack choices partly open | ARM modules, feed processing, execution model, buffer ownership, DMA/control software and recovery coordination |
| [Data Flow Design](architecture/data_flow.md) | 0.6 | End-to-end data-flow draft; system integration pending | Cross-component event movement, startup, backpressure, validity, recovery, reset and lifecycle |
| [Order Book Design](architecture/order_book_design.md) | 0.6 | Detailed PL design; RTL verification pending | Internal records, hashes, queues/lists, forwarding, event semantics, publication/retirement and invariants |
| [ARM–FPGA Interface](architecture/arm_fpga_interface.md) | 0.4 | Proposed ABI; RTL/Vivado implementation pending; optional future S2MM status-export ABI is outside the initial baseline | Register map, command/status semantics, snapshots, DMA ownership, progress identity, interrupt classes and recovery handshake |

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

| Document | Version | Status |
|---|---:|---|
| [Verification Plan](verification/verification_plan.md) | 0.17 | M0.2 accepted at the host-side level; M0 overall remains open; RTL/hardware verification remains pending |
| [M0.1 Event Traceability](verification/m0_1_event_traceability.md) | Accepted — host-side contract review | Six-operation field-to-implementation/test matrix; PROT-008 configured-session API and PROT-012 metadata boundaries pass; PROT-013 validates PROT fixtures and NT-001..NT-007 negative inputs against the schema with per-fixture validator/property assertions |

The plan defines verification levels, golden vectors, Python reference-model comparison, RTL assertions, AXI/DDR and DMA testing, six-operation functional coverage, software tests, fault injection, board acceptance gates and evidence recording. **M0.2 is accepted at the host-side tooling level; M0 remains open because M0.3–M0.5 acceptance work is incomplete.** The [M0 progress dashboard](verification/m0_progress_dashboard.md) is the concise status source of truth. The normalized-event schema defines the event field and profile contract; the semantic order-book vector schema defines the versioned stateful replay format. Existing subsystem-specific requirements in `order_book_design.md` and `arm_fpga_interface.md` remain authoritative for their detailed checks.

The independent Python order-book reference model is implemented under `../software/reference_engine/`. Its directed regression contains 77 tests and is registered as REF. The first semantic-vector set contains four scenarios and 30 complete per-event checkpoints and is registered as SEM. M0.3 remains open pending deterministic randomized replay and complete REF-001..REF-015 acceptance mapping.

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

For a first end-to-end read, follow this order:

1. Root `README.md` — project purpose, scope, platform and current status.
2. This documentation index — document ownership and reading map.
3. System Requirements — what the system must do and the constraints it must satisfy.
4. Market Data Protocol — source-feed semantics and the authoritative six-operation normalized-event contract.
5. Hardware Architecture — the Zynq PS/PL partition, memory and hardware interfaces.
6. Software Architecture — ARM-side responsibilities, feed handling and DMA/control software.
7. Data Flow Design — the end-to-end lifecycle across components.
8. Order Book Design — internal data structures, event updates, ordering and hazards.
9. ARM–FPGA Interface — proposed register, stream, buffer and status ABI.
10. Verification Plan, then the M0 Progress Dashboard — how the design is verified and what is actually accepted.
11. Performance Report — how performance will be measured; targets are not measured results.
12. Diagram Catalogue — visual index of the architecture and verification diagrams.

After this first pass, read the Python serializer and reference-engine documentation, then inspect the verification schemas, runners, versioned vectors and saved evidence. This follows the dependency direction from specification to implementation to verification evidence. The [Repository Package Manifest](../PACKAGE_MANIFEST.md) lists all package contents and setup commands.

## M0 verification references

- [`verification/m0_1_event_traceability.md`](verification/m0_1_event_traceability.md) — M0.1 normalized-event field and test traceability.
- [`verification/m0_3_reference_model_requirements.md`](verification/m0_3_reference_model_requirements.md) — REF-001 through REF-015 requirement-to-evidence matrix.
- [`verification/m0_3_semantic_vectors.md`](verification/m0_3_semantic_vectors.md) — versioned stateful event-vector format and execution procedure.
