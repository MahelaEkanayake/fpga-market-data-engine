# FPGA-Accelerated Real-Time Financial Market Data Processing Engine

An FPGA-accelerated system for real-time financial market-data processing, displayed order-book reconstruction and book analytics, developed for the AMD/Xilinx Zynq-7000 SoC platform.

## 1. Project Overview

Financial markets generate continuous streams of market-data messages describing displayed orders, executions, cancellations and replacements. Reconstructing the displayed market state requires applying these messages in the correct sequence while maintaining consistent order-level and price-level data.

This project explores FPGA hardware acceleration for market-data processing. The ARM Processing System (PS) performs network and feed-protocol processing, while the FPGA Programmable Logic (PL) reconstructs the displayed order book and calculates selected book analytics.

The initial implementation targets one selected instrument using Nasdaq TotalView-ITCH 5.0 message semantics and MoldUDP64 delivery framing.

The system is a **market-data consumer**. It reconstructs the displayed book from exchange-published events; it is not an exchange-side matching engine and does not accept or execute customer orders.

**Project event scope:** the FPGA normalized-event interface supports exactly six book operations: `ADD`, `EXECUTE`, `EXECUTE_WITH_PRICE`, `CANCEL`, `DELETE` and `REPLACE`. ITCH `P` Trade and `B` Broken Trade messages are outside this project: the ARM accounts for their feed sequence positions, validates message framing as required, and does not normalize or forward them to the FPGA. No trade-statistics engine, Match Number ledger, trade-reversal path or trade-contribution reporting is implemented.

## 2. Project Objectives

- Develop an FPGA-based market-data processing engine.
- Reconstruct a displayed order book from normalized market-data events.
- Maintain individual orders, price levels, price-time priority and best bid/ask.
- Calculate best bid, best ask, spread and selected displayed-book depth.
- Explore FPGA memory organization, DDR access patterns and data movement.
- Investigate pipelining, hazard detection, forwarding and concurrent processing.
- Evaluate throughput, event latency, timing closure and FPGA resource utilization.
- Maintain an engineering design that is documented, testable and reproducible.

## 3. System Architecture

The project uses the Zynq-7000 SoC, which integrates an ARM Processing System and FPGA Programmable Logic.

| Processing System (ARM PS) | Programmable Logic (FPGA PL) |
|---|---|
| UDP multicast reception | Normalized-event acceptance |
| MoldUDP64 framing and sequencing | Order-book reconstruction |
| ITCH 5.0 message parsing | Order-ID and price-level lookup |
| Feed-wide sequence management | Order and price-level updates |
| Selected-instrument filtering | Best bid, best ask and spread |
| Event normalization and semantic validation | Selected book analytics |
| DDR3 event staging and DMA control | Ordered processing progress and error reporting |
| Feed recovery coordination | Book-validity management |

The ARM prepares normalized events and transfers them to the FPGA. The FPGA maintains the displayed order book and reports processing progress, errors and book analytics to the ARM.

For functional development, an Ubuntu PC transfers test-vector files to
the ARM test application over Ethernet TCP. The ARM validates and stages
the normalized events in DDR3. The later live-feed mode uses UDP multicast
with MoldUDP64 sequencing and ITCH parsing on the ARM. Both modes feed the
same normalized-event interface and are never mixed within one stream
epoch.

The board-level hardware topology is documented in [Hardware Architecture](docs/architecture/hardware_architecture.md). ARM-side software modules, feed handling, DMA/buffer ownership and recovery coordination are documented in [Software Architecture](docs/architecture/software_architecture.md). The software-visible PS–PL register, snapshot, interrupt and buffer ABI is specified in [ARM–FPGA Interface](docs/architecture/arm_fpga_interface.md). The end-to-end event lifecycle is described in [Data Flow Design](docs/architecture/data_flow.md). The logical event contract and canonical serialization are specified in [Market Data Protocol](docs/protocol/market_data_protocol.md).

## 4. Target Hardware and Technologies

| Component | Technology |
|---|---|
| Development board | Digilent Arty Z7-20 |
| SoC | AMD/Xilinx Zynq-7020 (`XC7Z020-1CLG400C`) |
| Processor | Dual-core ARM Cortex-A9 |
| RTL language | SystemVerilog |
| FPGA development | AMD Vivado |
| Market-data protocol | Nasdaq TotalView-ITCH 5.0 |
| Live-feed delivery | MoldUDP64 over UDP multicast |
| Functional test upload | Ethernet TCP from PC to ARM |
| Hardware interfaces | AXI4, AXI4-Lite and AXI4-Stream |
| Data movement | AXI DMA / configured PS–PL data path |
| Reference model | Python |
| Development environment | Ubuntu Linux |

The exact DMA configuration, AXI data widths, HP-port setup, address map and clocking must be confirmed in the Vivado design. The AXI4-Stream event width does not by itself determine the DMA memory-mapped interface width.

## 5. Initial Order-Book Design Baseline

The current detailed design direction includes:

- One selected instrument and one logical displayed order book.
- Separate BUY and SELL sides.
- 1,024 active-order capacity and 1,024 price-level capacity; 4,096 active orders remains a stretch target.
- Order records and price-level records stored in DDR3 using proposed 32-byte fixed-size slots.
- Two 2,048-entry hash bucket tables stored in BRAM.
- Separate-chaining collision resolution for order-ID and price-level lookup.
- Doubly linked FIFO queues within each price level.
- Separate sorted doubly linked price-level lists for BUY and SELL.
- Separate free lists for order and price-level records.
- Multiple events in flight, with event-level publication and in-order retirement.
- Forwarding buffers for order records, price-level records and both hash-bucket tables.
- AXI backpressure when event or internal resources are unavailable.

The detailed layouts and control rules are in [Order Book Design](docs/architecture/order_book_design.md). Buffer depths, hash behaviour, transaction limits and record-field packing remain subject to implementation and measurement.

## 6. Performance Objectives

| Parameter | Initial target | Stretch target |
|---|---:|---:|
| Sustained event throughput | 1 million events/s | 10 million events/s |
| Active orders | 1,024 | 4,096 |
| PL clock frequency | 100 MHz | 200 MHz |

These are **provisional design targets, not measured results**. Actual performance will be established through simulation, synthesis, timing analysis and hardware benchmarking. The measurement method and empty result templates are maintained in the [Performance Report](docs/performance/performance_report.md).

Performance evaluation should include:

- Sustained accepted, published and retired events per second.
- Event initiation interval and acceptance-to-retirement latency.
- Hash-chain and sorted-list traversal lengths.
- DDR transactions and bytes transferred per event.
- Event-queue and forwarding-buffer occupancy.
- `TREADY` stall cycles and outstanding AXI transactions.
- LUT, flip-flop, BRAM and DSP utilization.
- Timing slack and timing-closure results.

Engine throughput must be distinguished from PS/DMA transfer overhead and end-to-end feed-processing throughput.

## 7. Development Roadmap

### Phase 1 — Requirements and detailed design

- Maintain consistency among system requirements, protocol and hardware architecture.
- Finalize record field slices, pointer encodings, state encodings and address calculations.
- Define the event/resource dependency rules and memory transaction semantics.

### Phase 2 — Memory and core data structures

- Verify the DDR AXI master with a memory model that introduces randomized latency.
- Implement order and price-level free lists.
- Implement both hash tables and collision chains.
- Implement per-price FIFO queues and sorted BUY/SELL price lists.
- Verify structural invariants independently.

### Phase 3 — Functional order-book engine

- Implement the six book operations: `ADD`, `CANCEL`, `DELETE`, `EXECUTE`, `EXECUTE_WITH_PRICE` and `REPLACE`.
- Maintain the independent Python reference model as the functional oracle for RTL comparison.
- Compare order state, price levels, aggregates, FIFO ordering and best prices after each event.
- Add directed and randomized tests.

### Phase 4 — Pipelined processing

- Add the event-tracking queue and ordered progress watermarks.
- Add in-order resource reservation and event-level publication.
- Add forwarding, age-aware version selection and hazard handling.
- Enable concurrent AXI transactions and verify same-record ordering.

The single-event engine is an intermediate verification milestone; it does not replace the selected multi-event final architecture.

### Phase 5 — ARM and FPGA integration

- Integrate the Zynq PS and PL.
- Implement normalized-event transfer, control/status and completion reporting.
- Configure and verify DMA, buffer management and memory interfaces.
- Verify event acceptance, publication, retirement, backpressure and error reporting.

### Phase 6 — Live market-data and recovery integration

- Implement Ethernet-based market-data reception.
- Integrate UDP multicast, MoldUDP64 sequencing and ITCH parsing.
- Implement selected-instrument filtering and event normalization.
- Confirm provider-specific retransmission and snapshot recovery behaviour.
- Ensure non-book ITCH message types are sequenced correctly but never converted into unsupported FPGA book events.

### Phase 7 — Performance evaluation

- Measure throughput, initiation interval, latency and backpressure.
- Evaluate DDR traffic, hash distribution and forwarding-buffer occupancy.
- Measure FPGA resource utilization and timing closure.
- Optimize bottlenecks using repeatable workloads and recorded results.

## 8. Documentation Structure

Engineering documentation is organized by subject under `docs/`. All diagrams are kept separately in the repository-root `diagrams/` folder so they can be reused by every document.

```text
.
├── README.md
├── PACKAGE_MANIFEST.md
├── .gitignore
├── requirements-dev.txt
├── diagrams/                         # 18 root-level Graphviz DOT/SVG pairs
│   ├── README.md
│   ├── 01_system_context.dot/.svg
│   ├── ...
│   └── 18_test_traceability.dot/.svg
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
│       └── m0_3_reference_model.md
├── software/
│   ├── python/event_serializer.py
│   └── reference_engine/
│       ├── README.md
│       ├── ARCHITECTURE.md
│       ├── events.py
│       ├── model.py
│       └── invariants.py
└── verification/
    ├── schemas/
    │   ├── README.md
    │   └── normalized_event_v1.schema.json
    ├── suite_registry.json
    ├── python/
    │   ├── run_m0_regression.py
    │   ├── vector_generation/
    │   ├── golden_vector_tests/
    │   ├── negative_tests/
    │   ├── protocol_tests/
    │   └── reference_model_tests/
    ├── vectors/
    │   ├── README.md
    │   ├── golden_vectors/
    │   ├── negative_test_vectors/
    │   ├── protocol_test_vectors/
    │   ├── generated_vectors/
    │   └── reference_model_vectors/
    └── reports/
        ├── evidence/
        ├── m02_vector_generation.md
        └── m0_serializer_verification.md
```


The end-to-end lifecycle is documented separately in [`data_flow.md`](docs/architecture/data_flow.md). All architecture diagrams are stored in the repository-root `diagrams/` directory; see the [diagram catalogue](diagrams/README.md).

| Category | Purpose |
|---|---|
| Requirements | Define system objectives, functional requirements and constraints |
| Protocol | Specify market-data messages, event semantics and serialized interface contract |
| Architecture | Describe hardware/software organization, memory and system interfaces |
| Verification | Define how functional and system-level correctness is demonstrated |
| Performance | Record measured synthesis, timing, throughput, latency and benchmark results |

For the document index, reading order and document ownership rules, see the [Documentation Index](docs/README.md).

## 9. Project Status

**Current stage: Python-side verification foundation implemented; M0 remains open.** The independent Python order-book reference engine is implemented; the current directed regression is 57 tests. See the M0 dashboard and evidence files for the latest execution record. GV, GEN, NT and PROT cover serializer/input validation, deterministic normalized-event generation and Python protocol-reference behaviour. The unified regression runs GV + GEN + NT + PROT + REF. Install host-side development dependencies using `python3 -m pip install -r requirements-dev.txt` (preferably inside a virtual environment).

The current documentation baseline includes System Requirements v0.9, Market Data Protocol v1.2, Hardware Architecture v0.9, Software Architecture v0.5, Order Book Design v0.6, Data Flow Design v0.6, ARM–FPGA Interface v0.4 and Verification Plan v0.13.

The updated host-side baseline is recorded by the included regression evidence after running the documented command. GV, GEN, NT, PROT and REF report different units; consult the M0 dashboard rather than treating suite totals as equivalent assertions. These counts use different reporting units and must not be summed as if they were individual assertions. The results establish only the tested Python behaviour; they do not demonstrate RTL correctness, AXI hardware behaviour, DMA operation, Zynq integration or board-level correctness. See `verification/reports/m0_serializer_verification.md`, `docs/verification/m0_3_reference_model.md` and `docs/verification/m0_progress_dashboard.md` for scope and evidence.

M0.1 contract review is complete: the 465-bit field map and event-validity matrix were cross-checked against Protocol §9.3; all eight PROT-001 examples pass the schema, independent protocol oracle and semantic serializer; PROT-011 covers 30 event-specific invalid combinations across all six operations; PROT-008 and PROT-012 cover runtime-session and metadata boundaries. PROT-013 validates 89 normalized-event instances from the PROT fixture set plus all seven NT negative inputs. Each NT fixture is otherwise valid and the schema regression asserts its intended validator/property failure, including the missing-field, float and Boolean cases. M0.2 now has a deterministic, versioned 60-event generated corpus (10 examples for each of the six operations), a byte-for-byte regeneration check, per-field width/type/missing-field checks, reserved-zero and timestamp checks, and canonical-byte comparison against both the independent protocol oracle and production serializer. M0.2 implementation and a clean commit-bound five-suite run are recorded. Final acceptance remains open because the uploaded archive's stored run identifies Git HEAD `f525504b36b9bea53da071a2b7281d8737fe555e` and combined-log SHA-256 `eb95572cc9c3b6ebe0e424114e1736b6673d473994557e96342ffdd43f8e0e87`, while the separately supplied local `main` transcript records HEAD `d5fa84f` and combined-log SHA-256 `72014a184ecbd48e7edba5165eca3f3332f509509761a5746edb207266783200`. Re-run on the exact clean current branch before acceptance. M0.3 has a working independent model and directed tests, but its full acceptance remains open: complete `REF-001`–`REF-015` traceability, add versioned semantic JSON vectors and deterministic randomized-sequence evidence. M0.4 (shared C/SystemVerilog interface definitions) remains planned; M0.5 (regression automation and evidence) is implemented in core form and still requires closeout review. Hardware RTL, DMA integration and board-level verification have not yet been demonstrated.

No throughput, latency, timing-closure or FPGA resource result should be reported as achieved until it has been measured and documented with its test conditions.

## 10. Project Scope and Boundaries

The project reconstructs displayed market state from exchange-published market-data events. It does not:

- Accept customer orders.
- Submit orders to an exchange.
- Match customer orders against resting orders.
- Execute exchange trades.
- Provide brokerage or exchange infrastructure.

The project supports exactly six normalized displayed-book operations: `ADD`, `EXECUTE`, `EXECUTE_WITH_PRICE`, `CANCEL`, `DELETE` and `REPLACE`. Normalized codes `0x07`, `0x08` and all other unsupported codes are rejected. Raw ITCH `P`/`B`/`Q` messages may be parsed and sequence-accounted by the ARM but do not generate FPGA events. No trade-statistics, Match Number ledger, reversal or trade-contribution subsystem is part of this project.

## 11. Design Dependencies and Open Items

The following items require detailed specification, implementation or verification:

- Global metadata versioning and dependency handling across in-flight events.
- Event-tag age comparison, wraparound and stream-epoch handling.
- Exact preflight resource requirements for each event, particularly `ADD` and `REPLACE`.
- Forwarding-buffer entry lifecycle, dependency tracking and release rules.
- BRAM bucket-table banking and read/write-port configuration.
- Actual DDR base addresses, AXI address width, HP-port configuration, clocks and interconnect.
- AXI transaction IDs, burst limits, response ordering and timeout/error handling.
- Hash distribution and linked-list performance under representative and adversarial workloads.
- Feed-provider multicast, retransmission, snapshot and snapshot-cutover behaviour.
- Optional future S2MM status-export format and acknowledgement semantics, only if separately approved.

These open items do not prevent starting the functional baseline; they should be resolved at the appropriate implementation stage.

## 12. Documentation Authority and Change Management

Each document owns a distinct part of the design. Update the authoritative document first when a shared requirement or interface changes, then update dependent documents.

| Concern | Authoritative document |
|---|---|
| Project scope, functional and non-functional requirements | [System Requirements](docs/requirements/system_requirements.md) |
| ITCH/MoldUDP64 facts, message mapping, normalized event fields and serialization | [Market Data Protocol](docs/protocol/market_data_protocol.md) |
| Board-level PS/PL partition, AXI/DMA integration, memory, clock/reset and hardware control | [Hardware Architecture](docs/architecture/hardware_architecture.md) |
| ARM software modules, runtime selection, feed processing, DMA/buffer ownership and recovery coordination | [Software Architecture](docs/architecture/software_architecture.md) |
| End-to-end data movement, operating modes, lifecycle, backpressure and recovery | [Data Flow Design](docs/architecture/data_flow.md) |
| Internal PL records, data structures, state transitions, forwarding and invariants | [Order Book Design](docs/architecture/order_book_design.md) |
| Software-visible register ABI, DMA buffer ownership and status snapshots; optional future S2MM export | [ARM–FPGA Interface](docs/architecture/arm_fpga_interface.md) |
| Verification methodology and test coverage | [Verification Plan](docs/verification/verification_plan.md) |
| Measured performance and benchmark evidence | [Performance Report](docs/performance/performance_report.md) |

Design decisions should be labelled as proposed, selected, implemented, verified, provisional or open. A selected design direction is not evidence that RTL exists or has passed verification.

---

**Project:** FPGA-Accelerated Real-Time Financial Market Data Processing Engine
**Target platform:** Digilent Arty Z7-20 (Zynq-7020)
**Primary languages:** SystemVerilog and Python
