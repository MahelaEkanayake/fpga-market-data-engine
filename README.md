# FPGA-Accelerated Real-Time Financial Market Data Processing Engine

An FPGA-accelerated market-data consumer for reconstructing a displayed order book and calculating market analytics from exchange-published events. The project targets the AMD/Xilinx Zynq-7000 SoC platform and uses an ARM Processing System (PS) alongside FPGA Programmable Logic (PL).

**Project status:** Requirements and architecture documentation baseline established; RTL implementation, functional verification, Vivado integration and hardware benchmarking remain pending.  
**Documentation baseline:** 4 December 2026  
**Target board:** Digilent Arty Z7-20  
**Target device:** Zynq-7020 (`XC7Z020-1CLG400C`)  
**Primary implementation languages:** SystemVerilog and Python

---

## 1. Project Overview

Financial markets generate continuous streams of market-data messages describing displayed orders, executions, cancellations, replacements and trades. A market-data consumer must apply these events in sequence to maintain an accurate representation of the displayed market state.

This project investigates FPGA hardware acceleration for order-book reconstruction and selected market analytics. The ARM Processing System handles network and feed-protocol processing, while the FPGA Programmable Logic performs the normalized-event processing and maintains the order-book state.

The initial implementation focuses on:

- One selected financial instrument and one logical displayed order book.
- Nasdaq TotalView-ITCH 5.0 message semantics.
- MoldUDP64 delivery framing and sequencing over UDP multicast.
- Separate BUY and SELL sides.
- Individual displayed-order records and feed-defined time priority within each price level.

The system is a **market-data consumer**. It is not an exchange-side matching engine, order-entry system or brokerage platform. It does not accept customer orders or execute trades on behalf of customers.

## 2. Project Objectives

- Reconstruct a displayed order book from sequenced market-data events.
- Maintain individual orders and price-level aggregates.
- Calculate best bid, best ask, spread and selected market-depth values.
- Add trade statistics and further analytics in a later development stage.
- Investigate FPGA-friendly data structures, memory organization and data movement.
- Explore pipelining, dependency tracking, forwarding and concurrent memory transactions.
- Evaluate event throughput, processing latency, DDR traffic and FPGA resource utilization.
- Maintain engineering documentation and reproducible verification assets.

## 3. System Architecture

The initial system divides responsibilities between the ARM PS and FPGA PL.

```text
Nasdaq TotalView-ITCH 5.0
          |
          v
   MoldUDP64 / UDP multicast
          |
          v
+-------------------------------------------+
| ARM Processing System (PS)               |
|                                           |
| - UDP reception                           |
| - MoldUDP64 framing and sequence tracking |
| - ITCH parsing and instrument filtering   |
| - Normalized event generation             |
| - Feed recovery coordination              |
| - Match Number ledger (later stage)       |
+-------------------------------------------+
          |
          | Normalized events
          | AXI4-Stream
          v
+-------------------------------------------+
| FPGA Programmable Logic (PL)              |
|                                           |
| - Event acceptance and validation         |
| - Order-book reconstruction               |
| - Order and price-level data structures   |
| - Best bid / best ask / spread             |
| - Ordered publication and retirement      |
| - Processing progress and error reporting |
| - Trade statistics (later stage)          |
+-------------------------------------------+
          |
          v
   Host monitoring / visualization
```

The PL also accesses the order and price-level record pools in PS-attached DDR3 through a dedicated AXI memory-master path and a Zynq PS High-Performance (HP) interface. The exact HP port, address map, clocking and interconnect configuration will be frozen and verified in Vivado.

The validity responsibilities are separate:

- `FEED_VALID` is owned by the ARM and represents feed continuity.
- `BOOK_VALID` is owned by the FPGA and represents confidence in the reconstructed displayed book.
- `TRADE_STATS_VALID` is tracked separately for trade-statistics correctness.

A valid feed does not automatically imply a valid FPGA book.

## 4. Initial Functional Scope

The first book-focused RTL milestone implements six normalized event types:

| Normalized event | Initial book behaviour |
|---|---|
| `ADD` | Create a displayed order and insert it at the tail of its price-level FIFO. |
| `CANCEL` | Reduce remaining displayed quantity; remove the order if its quantity reaches zero. |
| `DELETE` | Remove the order's entire remaining displayed quantity. |
| `EXECUTE` | Reduce the resting order quantity. |
| `EXECUTE_WITH_PRICE` | Reduce the resting order quantity using the event's explicit execution-price information. |
| `REPLACE` | Replace the old order reference with a new reference, quantity and price while inheriting the original side. |

`TRADE` and `TRADE_REVERSAL` are defined by the normalized protocol contract but are deferred to the later trade-statistics stage.

**Important:** `EXECUTE_WITH_PRICE` changes the displayed book regardless of the `PRINTABLE` flag. The flag controls whether the execution contribution is included in trade statistics; it does not control whether the resting order is reduced.

The normalized event contract defines a 465-bit logical payload serialized as 59 bytes and transferred over a 256-bit AXI4-Stream interface in two beats. Its `Quantity` field remains 32 bits. The FPGA zero-extends accepted values into its 64-bit internal order and aggregate quantity fields.

## 5. Target Hardware and Technologies

| Component | Technology / selection |
|---|---|
| Development board | Digilent Arty Z7-20 |
| SoC | AMD/Xilinx Zynq-7020 |
| Processor | Dual-core ARM Cortex-A9 |
| RTL language | SystemVerilog |
| FPGA development | AMD Vivado |
| Market-data protocol | Nasdaq TotalView-ITCH 5.0 |
| Delivery protocol | MoldUDP64 over UDP multicast |
| Hardware interfaces | AXI4, AXI4-Lite and AXI4-Stream |
| Event transport | 256-bit AXI4-Stream |
| Record memory | PS-attached DDR3 |
| Bucket-table memory | FPGA BRAM |
| Reference model | Python |
| Development environment | Ubuntu Linux |

AXI4-Stream event width, DMA memory-mapped width and PS HP-port width are distinct configuration choices. The stream-side event framing is specified in the protocol document; the DMA, interconnect and HP-port width conversion must be verified in the implemented Vivado design.

## 6. Selected Architecture Baseline

The following summarizes the current detailed-design direction. It is not a claim that the RTL has already been implemented or verified.

| Area | Current design |
|---|---|
| Active order capacity | 1,024; 4,096 is a stretch target requiring capacity redesign |
| Active price-level capacity | 1,024 |
| Order record | DDR3, fixed 32-byte record |
| Price-level record | DDR3, fixed 32-byte record |
| Internal quantities | 64-bit unsigned remaining and aggregate quantities |
| Normalized event quantity | 32-bit, zero-extended internally |
| Order-ID lookup | 2,048 BRAM bucket heads with separate chaining |
| Price-level lookup | 2,048 BRAM bucket heads with separate chaining |
| Order time priority | Doubly linked FIFO queue within each price level |
| Price ordering | Separate sorted doubly linked BUY and SELL lists |
| Record allocation | Separate order and price-level free lists |
| Record pointers | 11 bits; indices 0–1,023 valid; `NULL = 1,024` |
| Record-memory path | Dedicated PL AXI master through a PS HP path |
| Record-memory data width | 64-bit selected direction; exact Vivado configuration remains to be verified |
| Full-record transfer | Four 64-bit beats per 32-byte record |
| In-flight events | Multiple events, with dependency tracking and ordered publication/retirement |
| Event tracking queue | 16 entries; provisional depth |
| Forwarding structures | Separate order-record, price-level-record, order-bucket and price-bucket forwarding buffers; 16 entries each provisionally |
| Outstanding DDR operations | Up to four reads and four writes; provisional limits |
| Lookup concurrency | One outstanding lookup per order-ID lookup engine and per price-level lookup engine initially |
| Event visibility | Event-level publication after all required record, bucket and global-metadata updates are prepared |
| Completion ordering | In-order retirement, even if independent DDR responses complete in a different order |
| Backpressure | AXI4-Stream `TREADY`; events must not be silently dropped or overwritten |

The 2,048-bucket hash tables, 16-entry structures and four-outstanding transaction limits are design parameters to test. Hash functions do not guarantee uniform distribution, and sequential collision-chain traversal has data-dependent latency.

Detailed record fields, event procedures, forwarding rules, AXI transaction tracking, initialization and invariants are defined in [`docs/order_book_design.md`](docs/order_book_design.md).

## 7. Performance Objectives

| Parameter | Initial target | Stretch target |
|---|---:|---:|
| Sustained event throughput | 1 million events/s | 10 million events/s |
| Active orders | 1,024 | 4,096 |
| PL clock frequency | 100 MHz | 200 MHz |

These are **provisional design targets, not measured results**. Actual performance must be established through simulation, synthesis, timing analysis and hardware benchmarking.

Performance evaluation will include:

- Sustained accepted, published and retired events per second.
- Event initiation interval and acceptance-to-retirement latency.
- Hash-chain and sorted-list traversal lengths.
- DDR transactions and bytes transferred per event.
- Event-tracking and forwarding-buffer occupancy.
- `TREADY` stall cycles and outstanding AXI transactions.
- LUT, flip-flop, BRAM and DSP utilization.
- Timing slack and timing-closure results.

The event-engine rate must be distinguished from PS/DMA transfer overhead and complete end-to-end feed-processing throughput.

## 8. Development Roadmap

### Phase 1 — Detailed design and memory foundations

- Freeze record field slices, pointer encodings, state encodings and address calculations.
- Define BRAM bucket-table banking and configuration.
- Build and verify the DDR AXI master with a memory model that introduces randomized latency.
- Verify four-beat full-record reads and writes.

### Phase 2 — Core order-book structures

- Implement and verify order and price-level free lists.
- Implement both hash tables and collision chains.
- Implement per-price FIFO queues.
- Implement sorted BUY and SELL price-level lists.
- Verify the structural invariants independently.

### Phase 3 — Functional order-book engine

- Implement the six book operations in a single-event functional baseline.
- Develop an independent Python reference model.
- Compare order state, price levels, aggregates, FIFO ordering and best prices after each event.
- Add directed and randomized tests.

### Phase 4 — Pipelined processing

- Add the event-tracking queue and progress watermarks.
- Add in-order resource reservation and event-level publication.
- Add the four forwarding structures and age-aware version selection.
- Add hazard detection and multiple events in flight.
- Enable and verify concurrent AXI transactions.

The single-event engine is an intermediate verification milestone. It does not replace the selected final design direction with multiple events in flight.

### Phase 5 — ARM and FPGA integration

- Integrate the Zynq Processing System and Programmable Logic.
- Implement the normalized-event AXI4-Stream path.
- Configure and verify DMA, control/status registers and memory interfaces.
- Implement ARM-side accelerator control and buffer management.
- Verify event acceptance, publication, retirement and error reporting.

### Phase 6 — Live market-data and recovery integration

- Implement Ethernet-based market-data reception.
- Integrate UDP multicast, MoldUDP64 sequencing and ITCH parsing.
- Implement instrument selection and normalized-event generation.
- Confirm provider-specific retransmission and snapshot recovery details.
- Integrate the ARM Match Number ledger and trade-statistics correction path.

### Phase 7 — Performance evaluation

- Measure event throughput, initiation interval and latency.
- Evaluate DDR traffic, hash distribution and forwarding-buffer occupancy.
- Measure FPGA resource utilization and timing closure.
- Optimize bottlenecks based on repeatable workloads and recorded results.

## 9. Documentation Structure

Engineering documentation is maintained under `docs/`.

```text
.
├── README.md
└── docs/
    ├── README.md
    ├── system_requirements.md
    ├── market_data_protocol.md
    ├── hardware_architecture.md
    ├── order_book_design.md
    └── DOCUMENT_REVIEW_NOTES.md
```

The following directories and documents may be added as implementation progresses; they are not represented as completed artifacts in the current baseline:

```text
rtl/                         # Synthesizable SystemVerilog
tb/                          # Testbenches and assertions
sim/                         # Simulation scripts and test vectors
software/                    # ARM-side software and Python reference model
docs/diagrams/                # Architecture and data-structure diagrams
docs/decisions/               # Individual architecture decision records
docs/verification_plan.md     # Detailed verification plan
docs/performance_report.md    # Measured performance results
docs/software_architecture.md # ARM-side software design
docs/arm_fpga_interface.md    # Detailed interface specification
```

The current documents are organized by responsibility:

| Document | Purpose |
|---|---|
| [System Requirements](docs/system_requirements.md) | Defines what the system must do, its constraints, capacity assumptions, validity and recovery requirements, and performance objectives. |
| [Market Data Protocol](docs/market_data_protocol.md) | Defines ITCH/MoldUDP64 semantics, message mapping, the normalized event contract and canonical serialization. |
| [Hardware Architecture](docs/hardware_architecture.md) | Defines the board-level PS/PL partition, AXI and DMA integration, DDR/BRAM placement, clock/reset and system-level data flow. |
| [Order Book Design](docs/order_book_design.md) | Defines internal records, hash tables, queues, sorted price lists, event transitions, forwarding, memory transactions and verification invariants. |
| [Document Review Notes](docs/DOCUMENT_REVIEW_NOTES.md) | Records cross-document alignment, open engineering topics and recommended follow-up work. |

Start with the [Documentation Index](docs/README.md) for the reading order and document-authority boundaries.

## 10. Project Status

**Current stage: requirements and detailed architecture baseline established; implementation and validation pending.**

The current documentation establishes the project scope, feed contract, PS/PL responsibilities and first-pass internal order-book architecture.

The next implementation priority is to freeze the record layouts and pointer/address rules, then verify the DDR memory path and individual data structures before implementing the six event operations. Pipelining and concurrent memory access should be introduced after the single-event functional baseline is checked against the Python reference model.

No throughput, latency, timing-closure or FPGA resource result should be reported as achieved until it has been measured and documented with its test conditions.

## 11. Design Dependencies and Open Items

The following items still require detailed specification, implementation or verification:

- Exact global-metadata journaling and versioning across in-flight events.
- Event-tag age comparison, wraparound and stream-epoch handling.
- Exact preflight resource requirements for every event, especially `ADD` and `REPLACE`.
- Forwarding-buffer entry lifecycle, dependency tracking and release rules.
- BRAM primitive/banking and read/write port configuration for bucket tables.
- Actual DDR base addresses, AXI address width, HP port, clocks and interconnect.
- AXI transaction IDs, burst limits, response ordering and timeout/error handling.
- Hash distribution and linked-list performance under representative and adversarial workloads.
- Feed-provider multicast, retransmission, snapshot and snapshot-cutover behaviour.
- Detailed report transport and acknowledgement semantics between ARM and FPGA.

These are not reasons to defer the functional baseline; they are items to resolve at the appropriate implementation stage.

## 12. Documentation Authority and Change Management

Each document owns a different part of the design. Update the authoritative document first when a shared requirement or interface changes, then update dependent documents.

| Concern | Authoritative document |
|---|---|
| Project scope, functional and non-functional requirements | [System Requirements](docs/system_requirements.md) |
| ITCH/MoldUDP64 facts, message mapping, normalized event fields and serialization | [Market Data Protocol](docs/market_data_protocol.md) |
| Board-level PS/PL partition, AXI/DMA integration, memory, clock/reset and hardware control | [Hardware Architecture](docs/hardware_architecture.md) |
| Internal PL records, data structures, state transitions, forwarding and invariants | [Order Book Design](docs/order_book_design.md) |

Design decisions should be labelled as proposed, selected, implemented, verified, provisional or open. A selected design direction is not evidence that RTL exists or has passed verification.

---

**Project:** FPGA-Accelerated Real-Time Financial Market Data Processing Engine  
**Target platform:** Digilent Arty Z7-20 (Zynq-7020)  
**Primary languages:** SystemVerilog and Python
