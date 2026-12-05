# Engineering Documentation

This directory contains the engineering documentation for the **FPGA-Accelerated Real-Time Financial Market Data Processing Engine**.

The documents define system requirements, market-data protocol and normalized-event contract, hardware architecture, end-to-end data flow, detailed order-book design, verification approach and performance-evaluation plan.

**Documentation baseline:** 5 December 2026  
**Target platform:** Digilent Arty Z7-20 / Zynq-7020 (`XC7Z020-1CLG400C`)  
**RTL language:** SystemVerilog

---

## Repository layout

The documentation is organized into the following category folders:

```text
docs/
├── README.md
├── requirements/
│   └── system_requirements.md
├── protocol/
│   └── market_data_protocol.md
├── architecture/
│   ├── hardware_architecture.md
│   ├── data_flow.md
│   ├── order_book_design.md
│   ├── diagrams/
│   │   ├── README.md
│   │   ├── *.svg
│   │   └── *.dot
│   ├── software_architecture.md       # planned
│   ├── arm_fpga_interface.md          # planned
│   └── decisions/
├── verification/
│   └── verification_plan.md
└── performance/
    └── performance_report.md
```

The links below are relative to this `docs/` directory.

## 1. Requirements

Documents defining what the system must do and the constraints it must satisfy.

| Document | Version | Status | Description |
|---|---:|---|---|
| [System Requirements](requirements/system_requirements.md) | 0.4 | Architecture-aligned requirements baseline; implementation pending | Defines project scope, functional and non-functional requirements, capacity assumptions, performance objectives, validity conditions, recovery requirements and verification expectations. |

## 2. Protocol Specification

Documents defining the external market-data protocol and the normalized data contract between the ARM Processing System (PS) and FPGA Programmable Logic (PL).

| Document | Version | Status | Description |
|---|---:|---|---|
| [Market Data Protocol](protocol/market_data_protocol.md) | 0.7 | Protocol and normalized event contract specified; provider-specific recovery and implementation verification remain open | Specifies Nasdaq TotalView-ITCH 5.0, MoldUDP64 framing and sequencing, supported message types, event mapping, the 465-bit logical event payload, canonical 59-byte serialization and AXI4-Stream transfer semantics. |

## 3. Architecture and Design

Documents describing how the system is organized and how its hardware and software components are intended to work.

| Document | Version | Status | Description |
|---|---:|---|---|
| [Hardware Architecture](architecture/hardware_architecture.md) | 0.4 | Architecture-aligned design draft; Vivado integration and hardware validation pending | Describes the Zynq-7020 platform, ARM PS / FPGA PL partition, AXI interfaces, DDR3 and BRAM organization, DMA topology, clocking and hardware reset implementation. |
| [Order Book Design](architecture/order_book_design.md) | 0.2 | Detailed design baseline; RTL verification pending | Defines order and price-level records, hash tables, FIFO queues, sorted price lists, free lists, event operations, forwarding, dependency handling, memory access, initialization, fault handling and verification invariants. |
| [Data Flow Design](architecture/data_flow.md) | 0.1 | Initial end-to-end design draft; interface implementation pending | Defines PC TCP test upload, live UDP feed flow, startup, normalized-event processing, backpressure, recovery, reset/shutdown, operating modes and monitoring. |
| Software Architecture | — | Planned | Will define ARM-side software responsibilities, feed-processing components, event production, DMA/buffer management, control software and host application organization. |
| ARM–FPGA Interface | — | Planned as a separate detailed specification | Will consolidate stream framing, control/status registers, completion reports, buffer ownership, synchronization, reset and error reporting. The logical event contract is specified in [Market Data Protocol](protocol/market_data_protocol.md), while board-level integration is covered in [Hardware Architecture](architecture/hardware_architecture.md). |

### Architecture diagrams

Store system block diagrams, data-flow diagrams, memory maps, interface diagrams and order-book structure illustrations under `architecture/diagrams/`. Keep diagrams consistent with their authoritative design documents and label them as conceptual or implementation-verified.

### Architecture decisions

Store significant architecture decision records under `architecture/decisions/`. Each record should capture context, the selected approach, alternatives, rationale, trade-offs, consequences and verification status.

**Data-flow documentation:** [Data Flow Design](architecture/data_flow.md) is the authoritative end-to-end lifecycle document. It covers the PC test path, live-feed path, startup, normal event movement, backpressure, recovery, reset/shutdown, operating modes and monitoring. [Hardware Architecture](architecture/hardware_architecture.md) remains authoritative for physical PS/PL topology, AXI/DMA integration, memory placement, clocking and hardware reset implementation.

## Architecture diagram catalogue

See [architecture/diagrams/README.md](architecture/diagrams/README.md) for the nine conceptual diagrams and their editable Graphviz sources.

## 4. Verification

Documents defining how the system and its components will be tested.

| Document | Status | Description |
|---|---|---|
| [Verification Plan](verification/verification_plan.md) | Initial plan; coverage and implementation evidence to be developed | Defines module-level and system-level test scenarios, SystemVerilog assertions, Python reference-model comparison, AXI and DDR testing, backpressure, fault injection, recovery behaviour and on-board validation. |

The current verification principles and required invariants are also described in [Order Book Design](architecture/order_book_design.md), [System Requirements](requirements/system_requirements.md) and [Market Data Protocol](protocol/market_data_protocol.md).

## 5. Performance Analysis

Documents recording measured performance and optimization results.

| Document | Status | Description |
|---|---|---|
| [Performance Report](performance/performance_report.md) | Initial report; measured results pending | Records measured throughput, event latency, initiation interval, timing closure, FPGA resource utilization, DDR traffic, forwarding-buffer occupancy and benchmark results. |

The current goals of 100 MHz / 1 million events per second (initial) and 200 MHz / 10 million events per second (stretch) are **provisional targets, not achieved results**. Measured results must include configuration, test conditions and reproducible workloads.

## 6. Documentation Authority and Boundaries

Each document owns a specific part of the design. Other documents may summarize or reference that information, but should not redefine it independently.

| Concern | Authoritative document |
|---|---|
| Project scope, externally visible behaviour, functional and non-functional requirements | [System Requirements](requirements/system_requirements.md) |
| ITCH/MoldUDP64 protocol facts, message mapping, normalized event fields and canonical serialization | [Market Data Protocol](protocol/market_data_protocol.md) |
| Board-level PS/PL partition, AXI/DMA integration, DDR/BRAM, clock/reset and hardware control | [Hardware Architecture](architecture/hardware_architecture.md) |
| Internal PL records, hash tables, queues, sorted price lists, event transitions, forwarding and invariants | [Order Book Design](architecture/order_book_design.md) |
| End-to-end system data movement, startup, operating modes, backpressure, recovery, reset/shutdown and monitoring lifecycle | [Data Flow Design](architecture/data_flow.md) |
| Verification methodology and test coverage | [Verification Plan](verification/verification_plan.md) |
| Measured performance and benchmark evidence | [Performance Report](performance/performance_report.md) |

When a shared requirement or interface changes, update its authority document first, then update every dependent document and its revision history.

## 7. Documentation Conventions

The following conventions apply across engineering documents:

- **Requirements** describe what the system must achieve, not how the RTL is implemented.
- **Protocol specifications** describe external message formats, protocol semantics and internal data contracts.
- **Architecture documents** describe system organization, component responsibilities and hardware/software boundaries.
- **Detailed design documents** describe internal structures, state transitions, memory access and implementation rules.
- **Verification documents** describe how correctness is demonstrated.
- **Performance documents** record measured results, test conditions and comparisons.

Design statements should distinguish among:

- **Proposed:** an approach under consideration.
- **Selected:** an agreed design direction.
- **Implemented:** present in the source code or hardware design.
- **Verified:** demonstrated by a repeatable test with recorded evidence.
- **Provisional:** a parameter or target that still requires measurement or validation.
- **Open:** a question, dependency or external detail not yet resolved.

A selected design decision is not evidence that RTL exists or works. Illustrative calculations and example configurations must not be presented as measured implementation results.

### Revision and consistency rules

1. Update the document version, status and revision history when a specification changes.
2. Keep event codes, field widths, payload serialization, capacities and validity semantics consistent wherever they are repeated.
3. Label unmeasured queue depths, buffer capacities, hash assumptions and performance targets as provisional.
4. Record feed-provider-specific assumptions separately from protocol facts.
5. Update dependent documents when a shared contract changes.
6. Keep diagrams synchronized with the text and label conceptual diagrams separately from implementation-verified diagrams.
7. Record measured results only with their test conditions and evidence.

## 8. Recommended Reading Order

1. [System Requirements](requirements/system_requirements.md) — understand the system scope and what it must achieve.
2. [Market Data Protocol](protocol/market_data_protocol.md) — understand the source feed, message semantics and ARM–FPGA event contract.
3. [Hardware Architecture](architecture/hardware_architecture.md) — understand the board-level PS/PL partition, AXI, memory, DMA and hardware topology.
4. [Data Flow Design](architecture/data_flow.md) — follow startup, normal processing, backpressure, recovery, reset, modes and monitoring.
5. [Order Book Design](architecture/order_book_design.md) — understand the FPGA's internal records, data structures, event operations, forwarding and verification invariants.
6. [Verification Plan](verification/verification_plan.md) — understand the planned evidence for correctness.
7. [Performance Report](performance/performance_report.md) — review measured results as they become available.

The repository-level project overview, goals and development roadmap are in the [root README](../README.md).

## 9. Current Engineering Priorities

The documentation baseline is established across requirements, protocol, hardware, data flow and order-book design; implementation and validation remain pending. The next engineering work should focus on:

1. Freeze record bit slices, pointer encodings, state encodings and address calculations.
2. Define event-tag wraparound, global metadata versioning and exact per-event resource reservations.
3. Implement and verify the DDR AXI master using a memory model with randomized latency.
4. Implement the free lists, hash tables, per-price FIFO queues and sorted price lists.
5. Establish a correct single-event order-book baseline and compare it against an independent Python reference model.
6. Add event tracking, forwarding, dependency handling, publication and ordered retirement.
7. Enable concurrent AXI transactions and verify same-record hazards and response routing.
8. Integrate the ARM–FPGA event and control/status interfaces.
9. Validate on the Arty Z7-20 and record measured timing, resource use, throughput and latency.

The single-event implementation is an intermediate verification milestone. It does not replace the selected final architecture with multiple events in flight.

---

[← Return to Project README](../README.md)
