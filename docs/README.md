# Engineering Documentation

This directory contains the engineering documentation for the **FPGA-Accelerated Real-Time Financial Market Data Processing Engine**.

- **Documentation baseline:** 11 December 2026
- **Target platform:** Digilent Arty Z7-20 / Zynq-7020 (`XC7Z020-1CLG400C`)
- **RTL language:** SystemVerilog

---

## Repository layout

```text
repository-root/
├── README.md
├── PACKAGE_MANIFEST.md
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
│       └── m0_progress_dashboard.md
├── software/
│   ├── python/event_serializer.py
│   └── reference_engine/README.md   # canonical home for planned M0.3 model
└── verification/
    ├── python/run_m0_regression.py
    ├── python/{golden_vector_tests,negative_tests,protocol_tests}/
    ├── suite_registry.json
    ├── vectors/{golden_vectors,negative_test_vectors,protocol_test_vectors}/
    └── reports/
        ├── evidence/
        └── m0_serializer_verification.md
```

## 1. Requirements

| Document | Version | Status |
|---|---:|---|
| [System Requirements](requirements/system_requirements.md) | 0.7 | Architecture baseline established; Python serializer/protocol-reference suites passed; system implementation and M0 acceptance closeout pending |

The SRD owns system scope, external behaviour, functional/software requirements, capacities, validity, reset/recovery requirements and provisional performance objectives.

## 2. Protocol

| Document | Version | Status |
|---|---:|---|
| [Market Data Protocol](protocol/market_data_protocol.md) | 1.0 | ITCH/MoldUDP64 semantics and normalized-event contract specified; provider-specific recovery and implementation verification remain open |

The protocol document owns external feed semantics, message mapping, the 465-bit normalized-event payload, canonical serialization, AXI4-Stream framing and progress semantics.

## 3. Architecture and Design

| Document | Version | Status | Authority |
|---|---:|---|---|
| [Hardware Architecture](architecture/hardware_architecture.md) | 0.7 | Design draft; Vivado integration and validation pending | Zynq platform, PS/PL partition, AXI/DMA, DDR3/BRAM, clock/reset and hardware topology |
| [Software Architecture](architecture/software_architecture.md) | 0.3 | Initial ARM software design; runtime and network-stack choices partly open | ARM modules, feed processing, execution model, buffer ownership, DMA/control software and recovery coordination |
| [Data Flow Design](architecture/data_flow.md) | 0.4 | End-to-end data-flow draft; system integration pending | Cross-component event movement, startup, backpressure, validity, recovery, reset and lifecycle |
| [Order Book Design](architecture/order_book_design.md) | 0.4 | Detailed PL design; RTL verification pending | Internal records, hashes, queues/lists, forwarding, event semantics, publication/retirement and invariants |
| [ARM–FPGA Interface](architecture/arm_fpga_interface.md) | 0.2 | Proposed ABI; RTL/Vivado implementation and final report ABI pending | Register map, command/status semantics, snapshots, DMA ownership, progress identity, interrupt classes and recovery handshake |

### Architecture diagrams

See the [root-level diagram catalogue](../diagrams/README.md). All 18 diagrams are stored directly in the repository-root `diagrams/` directory, each as an SVG and editable Graphviz `.dot` source.

### Architecture boundaries

- The **hardware architecture** owns physical PS/PL connectivity and memory topology.
- The **software architecture** owns ARM-side software responsibilities and platform/runtime decisions.
- The **data-flow design** owns cross-component lifecycle and flow sequencing.
- The **order-book design** owns PL internal data structures and update/commit rules.
- The **ARM–FPGA interface specification** owns the software-visible register ABI, command/status semantics, buffer contract, snapshots and report-interface requirements.
- The **market-data protocol** owns external feed semantics and normalized-event encoding.

## 4. Verification

| Document | Version | Status |
|---|---:|---|
| [Verification Plan](verification/verification_plan.md) | 0.3 | Defines verification levels and acceptance gates; M0.1/M0.2 closeout, M0.3/M0.4, M0.5 automation closeout and hardware verification remain open |
| [M0 Progress Dashboard](verification/m0_progress_dashboard.md) | 1.0 | Authoritative M0.1–M0.5 status, latest unified regression summary and next development task |

The plan defines verification levels, golden vectors, Python reference-model comparison, RTL assertions, AXI/DDR and DMA testing, six-operation functional coverage, software tests, fault injection, board acceptance gates and evidence recording. Existing subsystem-specific requirements in `order_book_design.md` and `arm_fpga_interface.md` remain authoritative for their detailed checks.

The [Serializer and Input Validation Verification Report](../verification/reports/m0_serializer_verification.md) records GV, NT and PROT execution results and the limits of the Python evidence. The machine-readable suite registry is `../verification/suite_registry.json`; REF remains registered as NOT RUN until the M0.3 reference model exists.

The independent Python order-book reference model is planned under `../software/reference_engine/`. Its contract is the next active M0.3.1 task; no executable model is present yet.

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
