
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
