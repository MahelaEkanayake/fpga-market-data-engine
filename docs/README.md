# Engineering Documentation

This directory contains the engineering documentation for the **FPGA-Accelerated Real-Time Financial Market Data Processing Engine**.

The documents define the system requirements, market-data feed and normalized event contract, hardware architecture, internal order-book design, verification approach, and performance-evaluation plan.

**Documentation baseline:** 4 December 2026  
**Target platform:** Digilent Arty Z7-20 / Zynq-7020 (`XC7Z020-1CLG400C`)  
**RTL language:** SystemVerilog

---

## 1. Requirements

Documents defining what the system must do and the constraints it must satisfy.

| Document | Version | Status | Description |
|---|---:|---|---|
| [System Requirements](system_requirements.md) | 0.3 | Architecture-aligned baseline; implementation pending | Defines project scope, functional and non-functional requirements, capacity assumptions, performance objectives, validity conditions, recovery requirements, and verification expectations. |

## 2. Protocol Specification

Documents defining the external market-data protocol and the normalized data contract between the ARM Processing System (PS) and FPGA Programmable Logic (PL).

| Document | Version | Status | Description |
|---|---:|---|---|
| [Market Data Protocol](market_data_protocol.md) | 0.6 | Protocol and normalized event contract specified; provider-specific recovery and implementation verification remain open | Specifies Nasdaq TotalView-ITCH 5.0, MoldUDP64 framing and sequencing, supported message types, event mapping, the 465-bit logical event payload, canonical 59-byte serialization, and AXI4-Stream transfer semantics. |

## 3. Architecture and Design

Documents describing how the system is organized and how its hardware and software components are intended to work.

| Document | Version | Status | Description |
|---|---:|---|---|
| [Hardware Architecture](hardware_architecture.md) | 0.3 | Architecture-aligned design draft; Vivado integration and hardware validation pending | Describes the Zynq-7020 platform, ARM PS / FPGA PL partition, AXI interfaces, DDR3 and BRAM organization, DMA considerations, clocking, reset, control/status and market-data processing flow. |
| [Order Book Design](order_book_design.md) | 0.1 | Initial detailed design; RTL verification pending | Defines order and price-level records, hash tables, FIFO queues, sorted price lists, free lists, event operations, forwarding, dependency handling, memory access, initialization, fault handling and verification invariants. |
| Software Architecture | — | Planned | Will define ARM-side software responsibilities, feed-processing components, event production, DMA/buffer management, control software and host application organization. |
| ARM–FPGA Interface | — | Planned as a separate detailed specification | Will consolidate the physical and software-facing interface details, including stream framing, control/status registers, completion reports, buffer ownership, synchronization, reset and error reporting. The logical event contract is currently specified in [Market Data Protocol](market_data_protocol.md), while board-level integration is covered in [Hardware Architecture](hardware_architecture.md). |

### Architecture diagrams

A dedicated `diagrams/` directory may be added for system block diagrams, data-flow diagrams, memory maps, interface diagrams and order-book structure illustrations. The diagrams should be kept consistent with the authoritative design documents and clearly labelled as conceptual or implementation-verified.

### Architecture decisions

A dedicated `decisions/` directory may be added for significant engineering decisions. Each decision record should capture its context, selected approach, alternatives, rationale, trade-offs, consequences and verification status. The current consolidated decision baseline is recorded in [Order Book Design](order_book_design.md) and [Document Review Notes](DOCUMENT_REVIEW_NOTES.md).

**Data-flow documentation:** A separate `data_flow.md` is not currently maintained. The principal market-data processing flow is already described in Section 10 of [Hardware Architecture](hardware_architecture.md). Additional diagrams can be stored in `diagrams/` when created.

## 4. Verification

Documents defining how the system and its components will be tested.

| Document | Version | Status | Description |
|---|---:|---|---|
| Verification Plan | — | Planned | Will define module-level and system-level test scenarios, SystemVerilog assertions, Python reference-model comparison, AXI and DDR testing, backpressure, fault injection, recovery behaviour and on-board validation. |

The current verification principles and required invariants are described in [Order Book Design](order_book_design.md), [System Requirements](system_requirements.md) and [Market Data Protocol](market_data_protocol.md).

## 5. Performance Analysis

Documents recording measured performance and optimization results.

| Document | Version | Status | Description |
|---|---:|---|---|
| Performance Report | — | Planned | Will record measured throughput, event latency, initiation interval, timing closure, FPGA resource utilization, DDR traffic, forwarding-buffer occupancy and benchmark results. |

The current goals of 100 MHz / 1 million events per second (initial) and 200 MHz / 10 million events per second (stretch) are **provisional targets, not achieved results**. Measured results must include the test configuration and reproducible workload.

## 6. Documentation Authority and Boundaries

Each document owns a specific part of the design. Other documents may summarize or reference that information, but should not redefine it independently.

| Concern | Authoritative document |
|---|---|
| Project scope, externally visible behaviour, functional and non-functional requirements | [System Requirements](system_requirements.md) |
| ITCH/MoldUDP64 protocol facts, message mapping, normalized event fields and canonical serialization | [Market Data Protocol](market_data_protocol.md) |
| Board-level PS/PL partition, AXI/DMA integration, DDR/BRAM, clock/reset and hardware control | [Hardware Architecture](hardware_architecture.md) |
| Internal PL records, hash tables, queues, sorted price lists, event transitions, forwarding and invariants | [Order Book Design](order_book_design.md) |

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

1. [System Requirements](system_requirements.md) — understand the system scope and what it must achieve.
2. [Market Data Protocol](market_data_protocol.md) — understand the source feed, message semantics and ARM–FPGA event contract.
3. [Hardware Architecture](hardware_architecture.md) — understand the board-level PS/PL partition, AXI, memory, DMA and system data flow.
4. [Order Book Design](order_book_design.md) — understand the FPGA's internal records, data structures, event operations, forwarding and verification invariants.
5. [Document Review Notes](DOCUMENT_REVIEW_NOTES.md) — review cross-document alignment, open engineering topics and the recommended implementation order.

The repository-level project overview, goals and development roadmap are in the [root README](../README.md).

## 9. Current Engineering Priorities

The documentation baseline is established, but implementation and validation remain pending. The next engineering work should focus on:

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

# Engineering Documentation

This directory contains the engineering documentation for the FPGA-Accelerated Real-Time Financial Market Data Processing Engine.

The documentation defines the system requirements, market-data protocol, hardware and software architecture, verification strategy and performance evaluation.

## 1. Requirements

Documents defining the functional and non-functional requirements of the system.

| Document | Description |
|---|---|
| [System Requirements](requirements/system_requirements.md) | Defines project scope, functional requirements, performance objectives and system constraints. |

## 2. Protocol Specification

Documents defining the external market-data protocol and internal event representation.

| Document | Description |
|---|---|
| [Market Data Protocol](protocol/market_data_protocol.md) | Specifies Nasdaq TotalView-ITCH 5.0, MoldUDP64, supported message types, sequence management, recovery considerations and the normalized ARM–FPGA event interface. |

## 3. Architecture and Design

Documents describing system organization and detailed hardware/software design decisions.

| Document | Status | Description |
|---|---|---|
| [Hardware Architecture](architecture/hardware_architecture.md) | In development | Describes the Zynq-7020 platform, PS/PL organization, AXI interfaces, DMA, memory architecture, clocking and hardware processing. |
| [Order Book Design](architecture/order_book_design.md) | Planned | Defines order storage, price-level organization, lookup mechanisms, order updates and memory requirements. |
| [Software Architecture](architecture/software_architecture.md) | Planned | Defines ARM software, feed-processing software, accelerator control and host applications. |
| [ARM–FPGA Interface](architecture/arm_fpga_interface.md) | Planned | Specifies event transfers, registers, status reporting and synchronization between ARM and FPGA. |
| [Data Flow](architecture/data_flow.md) | Planned | Describes the movement of market-data events and processing results through the system. |

### Architecture Diagrams

The `architecture/diagrams/` directory contains system block diagrams, data-flow diagrams, memory maps, interface diagrams and other architectural illustrations.

### Architecture Decisions

The `architecture/decisions/` directory records significant engineering decisions, including their rationale, alternatives, trade-offs and verification status.

## 4. Verification

Documents defining how the system and individual components will be tested.

| Document | Status | Description |
|---|---|---|
| [Verification Plan](verification/verification_plan.md) | Planned | Defines functional verification, test scenarios, reference-model comparison, interface testing, error handling and hardware validation. |

## 5. Performance Analysis

Documents recording measured performance and optimization results.

| Document | Status | Description |
|---|---|---|
| [Performance Report](performance/performance_report.md) | Planned | Records throughput, latency, timing closure, FPGA resource utilization, memory performance and benchmark results. |

## 6. Documentation Conventions

The following conventions apply across engineering documents:

- **Requirements:** Describe what the system must achieve.
- **Protocol specifications:** Describe external message formats, semantics and internal data contracts.
- **Architecture documents:** Describe how the system is designed.
- **Verification documents:** Describe how correctness is demonstrated.
- **Performance documents:** Record measured results and comparisons.

Architectural decisions should distinguish between proposed, selected, implemented and experimentally verified approaches.

Illustrative calculations and example configurations must not be presented as measured implementation results.

Document revisions should be maintained consistently when changes affect related specifications or interfaces.

---

[← Return to Project README](../README.md)
