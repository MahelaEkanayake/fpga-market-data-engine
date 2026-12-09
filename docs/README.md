# Engineering Documentation

This directory contains the engineering documentation for the **FPGA-Accelerated Real-Time Financial Market Data Processing Engine**.

**Documentation baseline:** 9 December 2026  
**Target platform:** Digilent Arty Z7-20 / Zynq-7020 (`XC7Z020-1CLG400C`)  
**RTL language:** SystemVerilog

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
│   └── 15_status_snapshot.svg/.dot
└── docs/
    ├── README.md
    ├── requirements/
    │   └── system_requirements.md
    ├── protocol/
    │   └── market_data_protocol.md
    └── architecture/
        ├── hardware_architecture.md
        ├── software_architecture.md
        ├── data_flow.md
        ├── order_book_design.md
        ├── arm_fpga_interface.md
        └── decisions/
```


## 1. Requirements

| Document | Version | Status |
|---|---:|---|
| [System Requirements](requirements/system_requirements.md) | 0.6 | Architecture-aligned baseline; implementation and verification pending |

The SRD owns system scope, externally visible behaviour, functional/software requirements, initial/stretched capacities, validity, reset/recovery requirements and provisional performance goals.

## 2. Protocol

| Document | Version | Status |
|---|---:|---|
| [Market Data Protocol](protocol/market_data_protocol.md) | 0.9 | ITCH/MoldUDP64 semantics and normalized-event contract specified; provider-specific recovery and implementation verification remain open |

The protocol document owns external feed semantics, message mapping, the 465-bit normalized-event payload, canonical serialization, AXI4-Stream framing and progress semantics.

## 3. Architecture and Design

| Document | Version | Status | Authority |
|---|---:|---|---|
| [Hardware Architecture](architecture/hardware_architecture.md) | 0.6 | Design draft; Vivado integration and validation pending | Zynq platform, PS/PL partition, AXI/DMA, DDR3/BRAM, clock/reset and hardware topology |
| [Software Architecture](architecture/software_architecture.md) | 0.2 | Initial ARM software design; runtime and network-stack choices partly open | ARM modules, feed processing, execution model, buffer ownership, DMA/control software and recovery coordination |
| [Data Flow Design](architecture/data_flow.md) | 0.3 | End-to-end data-flow draft; proposed PS–PL ABI linked; integration pending | Cross-component event movement, startup, backpressure, validity, recovery, reset and lifecycle |
| [Order Book Design](architecture/order_book_design.md) | 0.3 | Detailed PL design; RTL verification pending | Internal records, hashes, queues/lists, forwarding, event semantics, publication/retirement and invariants |
| [ARM–FPGA Interface](architecture/arm_fpga_interface.md) | 0.1 | Proposed ABI baseline; RTL/Vivado implementation and final report ABI pending | Register map, command/status semantics, snapshots, DMA ownership, progress identity, interrupt classes and recovery handshake |

### Architecture diagrams

See [the diagram catalogue](../diagrams/README.md). All 15 diagrams are stored in the repository-root `diagrams/` directory; each is supplied as an SVG rendering and an editable Graphviz `.dot` source.

### Architecture boundaries

- The **hardware architecture** owns physical PS/PL connectivity and memory topology.
- The **software architecture** owns ARM-side software responsibilities and platform/runtime decisions.
- The **data-flow design** owns cross-component lifecycle and flow sequencing.
- The **order-book design** owns PL internal data structures and update/commit rules.
- The **ARM–FPGA interface specification** owns the software-visible register ABI, command/status semantics, buffer contract, snapshots and report-interface requirements.
- The **market-data protocol** owns message semantics and normalized event encoding.

## 4. Verification

**Verification Plan — planned.** It will define module- and system-level test scenarios, SystemVerilog assertions, Python reference-model comparison, AXI/DDR testing, backpressure, fault injection and on-board validation.

## 5. Performance Analysis

**Performance Report — planned.** It will record measured throughput, latency, initiation interval, timing closure, FPGA resource use, DDR traffic, forwarding occupancy and benchmark results.

The current goals of 100 MHz / 1 million events/s initially and 200 MHz / 10 million events/s as a stretch remain **provisional targets, not measured results**.

## 6. Documentation Authority

| Concern | Authoritative document |
|---|---|
| Project scope and requirements | System Requirements |
| ITCH/MoldUDP64 and normalized-event contract | Market Data Protocol |
| PS/PL topology, AXI/DMA, memory, clocks and reset | Hardware Architecture |
| ARM-side software modules and execution/runtime decisions | Software Architecture |
| End-to-end data flow and lifecycle | Data Flow Design |
| PL data structures and event-state invariants | Order Book Design |
| Test methodology and coverage | Verification Plan |
| Measured performance | Performance Report |
| Software/RTL ABI and register-level contract | ARM–FPGA Interface specification |

When a shared contract changes, update its authority document first, then update dependent documents and their revision histories.

## 7. Documentation Conventions

- Requirements describe what the system must achieve.
- Protocol specifications define feed semantics and data contracts.
- Architecture documents define component responsibilities and system organization.
- Detailed design documents define data structures and implementation rules.
- Verification documents define how correctness is demonstrated.
- Performance documents contain measured evidence, not design targets.

Use **selected**, **proposed**, **provisional**, **open**, **implemented** and **verified** consistently. Do not describe a proposed path or an unmeasured target as implemented or verified.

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

