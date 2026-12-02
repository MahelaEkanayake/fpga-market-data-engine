# FPGA-Accelerated Real-Time Financial Market Data Processing Engine

An FPGA-accelerated system for real-time financial market-data processing, order-book reconstruction and market analytics, developed using the AMD Xilinx Zynq-7000 SoC platform.

## 1. Project Overview

Financial markets generate continuous streams of market-data messages containing information about orders, executions, cancellations and trades.

Processing these messages requires maintaining an accurate representation of the market state while meeting demanding throughput and latency requirements.

This project explores the use of FPGA hardware acceleration to reconstruct an order book and calculate market analytics from exchange-published market data.

The system combines an ARM-based Processing System (PS) with FPGA Programmable Logic (PL), allowing software-oriented feed processing to work alongside dedicated hardware acceleration.

The initial implementation targets a single financial instrument using Nasdaq TotalView-ITCH 5.0 message semantics and MoldUDP64 delivery framing.

## 2. Project Objectives

- Develop an FPGA-based market-data processing engine.
- Reconstruct a displayed order book from incoming market-data events.
- Calculate best bid, best ask, spread and market depth.
- Implement trade statistics and additional market analytics.
- Explore efficient FPGA memory organization and data movement.
- Investigate pipelining and parallel processing techniques.
- Evaluate throughput, processing latency and FPGA resource utilization.
- Develop a documented and reproducible hardware acceleration project.

## 3. System Architecture

The project uses the Zynq-7000 SoC, which integrates an ARM Processing System and FPGA Programmable Logic.

The initial processing responsibilities are divided as follows:

| Processing System (ARM) | Programmable Logic (FPGA) |
|---|---|
| UDP multicast reception | Normalized event acceptance |
| MoldUDP64 decoding | Order-book reconstruction |
| Feed sequence management | Order lookup and updates |
| ITCH 5.0 parsing | Best bid and ask calculation |
| Instrument filtering | Market analytics |
| Event normalization | Processing status and reporting |
| Recovery coordination | Hardware error reporting |

The ARM prepares normalized events and transfers them to the FPGA for processing. The FPGA maintains the order-book state and calculates the selected analytics.

## 4. Target Hardware and Technologies

| Component | Technology |
|---|---|
| Development board | Digilent Arty Z7-20 |
| SoC | AMD/Xilinx Zynq-7020 |
| Processor | Dual-core ARM Cortex-A9 |
| RTL language | SystemVerilog |
| FPGA development | AMD Vivado |
| Market-data protocol | Nasdaq TotalView-ITCH 5.0 |
| Delivery protocol | MoldUDP64 over UDP multicast |
| Hardware communication | AXI4, AXI4-Lite and AXI4-Stream |
| Data movement | AXI DMA |
| Reference model | Python |
| Development environment | Ubuntu Linux |

## 5. Performance Objectives

| Parameter | Initial target | Stretch target |
|---|---:|---:|
| Event throughput | 1 million events/s | 10 million events/s |
| Active orders | 1,024 | 4,096 |
| FPGA clock frequency | 100 MHz | 200 MHz |

These are provisional design targets, not measured results. Actual performance will be established through simulation, synthesis, timing analysis and hardware benchmarking.

## 6. Development Roadmap

**Phase 1 – Functional FPGA Accelerator**

- Develop the order-book processing engine.
- Establish the normalized event interface.
- Implement a sequential processing baseline.
- Develop a Python reference model.
- Verify hardware functionality using generated test data.

**Phase 2 – ARM and FPGA Integration**

- Integrate the Zynq Processing System and Programmable Logic.
- Configure AXI DMA and memory interfaces.
- Develop ARM software for accelerator control.
- Verify data transfers and processing completion.

**Phase 3 – Performance Optimization**

- Investigate pipelining and parallel processing.
- Optimize memory organization and access patterns.
- Evaluate FPGA resource utilization.
- Benchmark throughput and latency.

**Phase 4 – Live Market-Data Integration**

- Implement Ethernet-based market-data reception.
- Integrate UDP multicast and MoldUDP64 processing.
- Implement ITCH message parsing.
- Develop feed recovery and snapshot synchronization.

## 7. Documentation Structure

All engineering documentation is maintained under the `docs/` directory.

The following structure defines the documentation organization:

```text
docs/
│
├── README.md
│
├── requirements/
│   └── system_requirements.md
│
├── protocol/
│   └── market_data_protocol.md
│
├── architecture/
│   ├── hardware_architecture.md
│   ├── software_architecture.md
│   ├── order_book_design.md
│   ├── arm_fpga_interface.md
│   ├── data_flow.md
│   │
│   ├── diagrams/
│   └── decisions/
│
├── verification/
│   └── verification_plan.md
│
└── performance/
    └── performance_report.md
```

The documentation is organized into five major areas:

| Category | Purpose |
|---|---|
| Requirements | Define system objectives, functional requirements and constraints |
| Protocol | Specify market-data messages, event semantics and data representation |
| Architecture | Describe hardware, software, memory organization and system interfaces |
| Verification | Define functional and system-level verification strategies |
| Performance | Record synthesis results, timing analysis and measured benchmarks |

Refer to the [Documentation Index](docs/README.md) for detailed descriptions and links to individual documents.

## 8. Project Status

**Current development stage: Requirements and architecture design.**

The initial system requirements, market-data protocol specification and hardware architecture documents are under development.

The next design milestone is the detailed order-book architecture, including order storage, price-level organization, lookup mechanisms and memory requirements.

Implementation and performance results will be documented as the project progresses.

## 9. Project Scope

This project is a market-data consumer that reconstructs market state from exchange-published messages.

It is not an exchange matching engine, order-entry system or brokerage platform.

---

**Project:** FPGA-Accelerated Real-Time Financial Market Data Processing Engine

**Target platform:** Digilent Arty Z7-20 (Zynq-7020)

**Primary languages:** SystemVerilog and Python
