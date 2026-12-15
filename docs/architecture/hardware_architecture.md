# Hardware Architecture

**Project:** FPGA-Accelerated Real-Time Financial Market-Data Processing Engine
**Target board:** Digilent Arty Z7-20
**Target SoC:** AMD/Xilinx Zynq-7020 (`XC7Z020-1CLG400C`)
**Implementation language:** SystemVerilog
**Version:** 0.10


**Aligned sources:** `system_requirements.md` v0.11; `market_data_protocol.md` v1.3; `order_book_design.md` v0.7; `data_flow.md` v0.7; `software_architecture.md` v0.6; `arm_fpga_interface.md` v0.5

**Design status:** Architecture-aligned design draft — major order-book and memory decisions selected; Vivado integration, RTL verification and performance measurement pending.

**Maintenance date:** 15 December 2026. Version 0.10 reconciles the PS/PL, DMA/DDR directions, distinct accelerator AXI4-Lite control path, lookup/reservation pipeline order, interrupt-source set and current contract references. Version 0.9 corrects the event inventory, register ownership and memory/status descriptions. Version 0.8 aligned the architecture with the six-operation book-only normalized-event contract in protocol v1.1; the physical PS/PL topology remains a proposed design pending Vivado integration.

---

## Document Status and Design Conventions

### Revision 0.10 changes

- Corrected the data-flow and PS/PL topology diagrams, including MM2S/S2MM memory directions and control-path separation.
- Aligned event lookup, dependency checking, resource reservation and preparation order.
- Reconciled status/interrupt wording and document references.

### Revision 0.9 changes

- Corrected the normalized-event inventory to exactly six supported operations.
- Clarified ARM ownership of `FEED_VALID` and `TEST_SOURCE_VALID`; these are not PL accelerator AXI4-Lite registers.
- Aligned initial progress/error/book-status delivery with the AXI4-Lite snapshot/status interface; S2MM export is optional future scope.
- Corrected memory terminology, current document references and revision metadata.

### Revision 0.8 changes

- Aligned hardware interfaces and responsibilities with the six-operation book-only normalized-event profile (`market_data_protocol.md` v1.1); removed trade-statistics, Match Number ledger and reversal paths from scope.

### Revision 0.7 changes

- Added `verification_plan.md` v0.4 as the cross-layer authority for AXI/DDR memory-model tests, DMA integration checks, PS/PL bring-up, reset/fault injection and board acceptance evidence.
- Clarified that the planned first integration tests are control-register access, initialization and a known-pattern MM2S smoke test; these do not demonstrate order-book functionality.

### Revision 0.6 changes

- Added `arm_fpga_interface.md` v0.3 as the proposed owner of accelerator register offsets/semantics, coherent snapshots, progress exposure and interrupt-source classes. Clarified that accelerator AXI4-Lite and AXI DMA control apertures are distinct.

### Revision 0.5 changes

- Added `software_architecture.md` v0.4 as the authority for ARM-side software modules, Phase 1 bare-metal execution proposal, DMA/buffer ownership and live-feed software responsibilities.
- Clarified that the Phase 1 bare-metal proposal does not select the final runtime or network stack for live-feed operation.
- Updated the PS–PL/DDR3 diagram to distinguish the event DMA path from the dedicated PL record-memory master and to mark the HP/interconnect topology as implementation-dependent.
- Clarified the AXI DMA width constraint: a 256-bit AXI4-Stream channel requires a memory-mapped channel width of at least 256 bits; the proposed 64-bit PS HP path therefore requires a memory-mapped width-conversion stage.
- Embedded updated PS–PL hardware and startup diagrams.

### Revision 0.4 changes

- Selected Ethernet TCP from the PC to the ARM test application for functional test-vector upload; retained UDP multicast/MoldUDP64 for the later live-feed path.
- Added the standalone end-to-end data-flow document and clarified its ownership relative to the hardware architecture.
- Added operational-mode, test-source validity, stream-epoch, reset/shutdown and monitoring/status-snapshot integration requirements.
- Clarified that `LAST_ACCEPTED`, `LAST_PUBLISHED` and `LAST_RETIRED` are distinct from DMA completion and are interpreted within the active stream epoch.

### Revision 0.3 changes

- Aligned the document with SRD v0.3, protocol v0.6 and order-book design v0.1.
- Selected DDR3 for both 32-byte order and price-level record pools.
- Selected BRAM for the two 2,048-entry hash bucket tables and PL registers for global metadata.
- Added the dedicated 64-bit record-memory AXI master through a PS HP path.
- Added the multi-event tracker, four forwarding structures, event-level publication and in-order retirement model.
- Reconciled backpressure, reset/fault recovery, progress watermarks and the functional-first implementation sequence.


This document records the hardware architecture and the reasoning behind its current direction. It is a working engineering document, not a claim that every block has already been implemented or verified. The software-visible register ABI and command/snapshot semantics are specified in `arm_fpga_interface.md`; this document retains authority for physical bus topology, widths, clocks, resets and Vivado integration.

The following labels are used throughout:

The protocol boundary is based on `market_data_protocol.md` v1.3, which selects Nasdaq TotalView-ITCH 5.0 over MoldUDP64/UDP multicast and defines the normalized ARM–FPGA event contract. Protocol facts and message semantics are owned by that document; this document defines the hardware implementation of the contract.

- **Confirmed platform fact** — a property of the selected board or SoC, supported by the manufacturer documentation.
- **Agreed project direction** — a decision made for the current development plan.
- **Proposed design** — the current recommended approach, subject to implementation and verification.
- **To be evaluated** — an option that should be compared through analysis, synthesis, simulation or measurement before adoption.
- **Measured result** — a value obtained from the actual implementation. No performance values in this draft should be treated as measured results unless explicitly identified as such.

### Current development approach

The project is planned in three stages:

1. **Functional baseline:** develop the FPGA accelerator with bare-metal ARM software. Use test vectors generated by a PC/Python reference model. Verify functional correctness before attempting aggressive optimization.
2. **Embedded-system extension:** add live Ethernet market-data reception and normalization on the Processing System (PS). Phase 1 uses the proposed bare-metal baseline; the live-feed runtime and network stack remain open for evaluation as specified in `software_architecture.md`.
3. **Pipeline integration and benchmarking:** first validate the single-event functional baseline, then implement the selected multi-event tracker, forwarding and dependency controls. Measure the complete data path and evaluate further lookup concurrency, caching and scatter-gather DMA only where measurements justify them.

The Phase 1 test environment generates normalized events conforming to `market_data_protocol.md` v1.3. The only normalized event operations in this project are `ADD`, `EXECUTE`, `EXECUTE_WITH_PRICE`, `CANCEL`, `DELETE` and `REPLACE`. The PC-to-board test-data transport is Ethernet TCP to the ARM test application. The ARM validates and stages test data in DDR3 before DMA submission. Phase 1 does not require live UDP multicast or a production feed connection. No trade-statistics, Match Number ledger, trade-reversal or trade-contribution subsystem is planned or implemented.

## Embedded diagrams

The planned block, memory, DMA and board-level checks are coordinated by [Verification Plan](../verification/verification_plan.md) v0.22.

![System context](../../diagrams/01_system_context.svg)

![PS–PL hardware and DDR3 connectivity](../../diagrams/03_ps_pl_hardware.svg)

![Platform startup and initialization](../../diagrams/09_startup_initialization.svg)

The PS HP path, DMA memory-side width, stream width conversion, address map and exact Vivado topology must be confirmed in the implemented block design. The diagram explicitly keeps the DMA masters separate from the dedicated record-memory master while showing their shared DDR-controller bandwidth.

---

# 1. Introduction

## 1.1 Purpose

The purpose of this project is to develop an FPGA-accelerated system for real-time financial market-data processing, focusing on order-book reconstruction and market-data analytics.

The design uses the Processing System (PS) of the Zynq-7000 SoC for software-oriented tasks and the Programmable Logic (PL) for dedicated hardware processing. The initial implementation will prioritize functional correctness and a measurable baseline before more complex hardware optimizations are introduced.

## 1.2 Project Overview

The project consumes Nasdaq TotalView-ITCH 5.0 market-data messages delivered using MoldUDP64 over UDP multicast. The initial scope is one selected instrument. The ARM Processing System (PS) receives and sequences the complete feed, parses ITCH messages, filters the selected instrument, and converts applicable messages into the project's normalized event format. The FPGA Programmable Logic (PL) consumes those normalized events in order, reconstructs the displayed order book, and calculates selected analytics.

The initial normalized event contract is defined in `market_data_protocol.md` v1.3. It supports exactly six displayed-book operations: `ADD` (`0x01`), `EXECUTE` (`0x02`), `EXECUTE_WITH_PRICE` (`0x03`), `CANCEL` (`0x04`), `DELETE` (`0x05`) and `REPLACE` (`0x06`). Normalized codes `0x07`, `0x08` and all unknown values are unsupported and must be rejected by the PL before state mutation. ITCH `P` and `B` source messages are feed-sequenced and framing-validated by the ARM but are not normalized or forwarded to the FPGA. ITCH `S`, `R` and `H` are handled by ARM feed/instrument-state logic; `Q` is recognized and sequence-accounted but does not create a displayed-book event.

The FPGA maintains the displayed order-level book and derives best bid, best ask, spread and selected market depth. The 465-bit normalized payload and 59-byte canonical serialization are retained unchanged. `execution_price`, `match_number` and `event_flags` are reserved-zero fields in this book-only profile.
## 1.3 Scope

The project is a market-data consumer for one selected instrument. It reconstructs the displayed order book from the selected feed's sequenced messages and calculates the analytics defined in the SRD and protocol specification.

The project is **not** an exchange-side matching engine. It does not accept customer orders, submit orders to an exchange, match incoming customer orders, execute trades, or provide brokerage/exchange infrastructure.

The selected application protocol, delivery framing and normalized event contract are specified in `market_data_protocol.md` v1.3. Feed-specific recovery-service availability, snapshot synchronization details, and implementation conformance remain open items in that protocol document.

## 1.4 Design Objectives

### Hardware acceleration

Use dedicated programmable logic to execute suitable event-processing and analytics operations in hardware. The actual benefit must be established by comparing the FPGA implementation with an appropriate software baseline.

### Throughput

Design the processing path to sustain the required input event rate without losing events. The required rate and the acceptable burst profile must be defined in the system requirements.

### Predictable processing behaviour

Use a pipelined and clock-constrained hardware design with understood latency and throughput. End-to-end latency must account for buffering, DMA, DDR access, software, and communication—not only the FPGA pipeline.

### Efficient data movement

Use DMA for bulk movement between system memory and the hardware processing path where measurements justify it. The ARM processor remains responsible for software control, buffer management and error handling.

### Data correctness and consistency

Preserve the required event ordering, apply event updates correctly, detect invalid or missing data where the feed protocol allows it, and avoid reporting an order book as valid after an unrecovered data loss.

### Modularity and verifiability

Separate event decoding, order lookup, order-book updates, analytics, interfaces and control. Verify functional behaviour against a Python reference model and use simulation and hardware measurements to evaluate the implementation.

## 1.5 Terminology and Abbreviations

| Term | Meaning |
|---|---|
| AXI | Advanced eXtensible Interface |
| AXI4-Lite | Simplified memory-mapped AXI interface, commonly used for control and status registers |
| AXI4-Stream | Streaming interface for transferring data without memory addresses |
| BRAM | Block RAM; embedded memory resources in the FPGA fabric |
| CDC | Clock-domain crossing |
| DDR3 | Double Data Rate 3 synchronous dynamic random-access memory |
| DMA | Direct Memory Access |
| DSP | Digital Signal Processing slice/resource in the FPGA fabric |
| FF | Flip-flop |
| FIFO | First In, First Out buffer |
| GIC | Generic Interrupt Controller |
| GP | General-Purpose PS-to-PL AXI interface |
| HP | High-Performance PS-to-PL AXI interface |
| ISR | Interrupt Service Routine |
| LUT | Look-Up Table; a programmable logic resource |
| MM2S | Memory-Mapped to Stream; DMA reads memory and produces a stream |
| MMIO | Memory-Mapped Input/Output |
| OCM | On-Chip Memory in the Processing System |
| PL | Programmable Logic |
| PS | Processing System |
| QSPI | Quad Serial Peripheral Interface |
| ITCH | Nasdaq TotalView-ITCH application-level market-data message protocol |
| MoldUDP64 | UDP-based framing and sequencing protocol used by the selected feed |
| Stock Locate | Feed-provided current-day instrument identifier |
| Order Reference Number | ITCH identifier for a displayed order |
| Match Number | Reserved-zero field in the normalized book-only event payload; source ITCH Match Numbers are not forwarded to the FPGA |
| FEED_VALID | ARM-owned status indicating feed/session sequence continuity |
| BOOK_VALID | PL-owned status indicating whether the displayed order book is trustworthy |
| TDATA | AXI4-Stream data bus |
| TVALID / TREADY | AXI4-Stream source-valid / sink-ready handshake signals |
| TKEEP | AXI4-Stream byte-lane validity qualifier |
| TLAST | AXI4-Stream packet-boundary indicator |
| S2MM | Stream to Memory-Mapped; DMA consumes a stream and writes memory |
| SoC | System on Chip |
| RTL | Register-Transfer Level |
| WNS | Worst Negative Slack; worst setup slack reported for the analyzed paths |
| TNS | Total Negative Slack; sum of negative setup slack across violating paths |

## 1.6 Requirements Baseline and Initial System Limits

This architecture follows `system_requirements.md` v0.11, `market_data_protocol.md` v1.3 and `software_architecture.md` v0.6. The requirements and protocol documents are the authority for scope, event semantics and the logical ARM–FPGA contract.

- One selected financial instrument and one logical displayed order book.
- Individual-order-level representation with separate BUY and SELL sides.
- Unique active 64-bit ITCH Order Reference Numbers.
- Price ordering and feed-defined time ordering within each price level.
- Initial capacity: at least **1,024 simultaneously outstanding orders**.
- Stretch capacity for evaluation: **4,096 simultaneously outstanding orders**.
- External feed: Nasdaq TotalView-ITCH 5.0 over MoldUDP64/UDP multicast.
- ARM feed handling: complete-feed session/sequence processing before selected-instrument filtering.
- Normalized event contract: exactly six supported book operations and a 465-bit logical payload serialized as 59 bytes.
- AXI4-Stream event interface: 256-bit `TDATA`, two beats per event, with protocol-defined `TKEEP` and per-event `TLAST`.
- Provisional sustained throughput goals: **1 million events/s initially** and **10 million events/s as a stretch goal**.
- Provisional PL clock goals: **100 MHz initially** and **200 MHz as a stretch goal**, subject to timing closure.
- Processing latency is to be measured and characterized; no numerical latency guarantee is specified.

The prototype remains a market-data consumer. It does not implement exchange-side order matching, customer order acceptance or automated trading. Feed operational parameters, recovery-service availability, optional future S2MM status-export details and hardware implementation conformance remain open.

# 2. Hardware Platform

## 2.1 Development Board Identification

**Selected board:** Digilent Arty Z7-20
**FPGA/SoC device:** `XC7Z020-1CLG400C`

The Arty Z7-20 is a Zynq-7000 development board that combines an ARM-based Processing System and FPGA Programmable Logic in one device. It also provides external DDR3 memory and board-level interfaces useful for embedded development and testing.

The board is selected as the development and prototyping platform for this project. Its integrated ARM processor and FPGA fabric allow software control and hardware acceleration to be developed on the same SoC.

## 2.2 Zynq-7020 SoC Architecture

The Zynq-7020 contains two principal subsystems:

1. **Processing System (PS):** fixed-function processing hardware, including the ARM Cortex-A9 processing subsystem, memory controllers, interconnect and peripheral controllers.
2. **Programmable Logic (PL):** FPGA fabric that can be configured to implement custom datapaths, state machines, buffers and hardware accelerators.

The PS and PL communicate through the SoC's supported interfaces, including AXI interfaces, clocks, interrupts and other integration signals. The accelerator AXI4-Lite control/status slave is a separate PS-visible endpoint from the AXI DMA `S_AXI_LITE` register bank; both are reached through the PS control interconnect.

```text
+----------------------------------------------------------+
|                    Zynq-7020 SoC                         |
|                                                          |
|  +---------------------------+  +----------------------+  |
|  | Processing System (PS)    |  | Programmable Logic   |  |
|  |                           |  | (PL)                 |  |
|  | Dual ARM Cortex-A9        |  | Custom RTL           |  |
|  | DDR3 controller           |  | Event processing     |  |
|  | Ethernet / USB / SD       |  | Order-book logic     |  |
|  | AXI interfaces            |  | FIFOs / BRAM / DSP   |  |
|  +-------------+-------------+  +-----------+----------+  |
|                |                            |             |
|                +----------- AXI ------------+             |
+----------------------------------------------------------+
```

The diagram is conceptual. The detailed interfaces and connectivity are defined in later sections.

## 2.3 Processing System Resources

The selected board's Zynq-7020 provides a dual-core ARM Cortex-A9 processor subsystem. Digilent specifies a 650 MHz dual-core Cortex-A9 processor for the Arty Z7 board family.

The PS includes the fixed-function resources needed to run embedded software and manage the PL accelerator. Relevant responsibilities for this project include:

- System initialization and control.
- Preparing or receiving normalized market-data records.
- Managing input and output buffers.
- Configuring and controlling DMA transfers.
- Handling DMA and accelerator interrupts or status.
- Reporting results and errors to a host or test application.
- In the embedded-feed stage, UDP/MoldUDP64 reception, feed-wide sequencing, ITCH 5.0 parsing, selected-instrument filtering and normalized-event generation.

The Zynq-7000 PS also includes 256 KB of on-chip RAM (OCM). OCM is a small PS-side memory resource and is not a replacement for the board's 512 MB DDR3 memory.

## 2.4 Programmable Logic Resources

The XC7Z020 provides the following principal PL resources. These are device specifications, not estimates of the resources that this project will consume.

| Resource | XC7Z020 capacity | Potential use in this project |
|---|---:|---|
| Logic cells | Approximately 85,000 | Overall programmable logic capacity indicator |
| LUTs | 53,200 | Combinational logic, decoding, control and selection |
| Flip-flops | 106,400 | Pipeline registers, counters, state and control registers |
| Block RAM | 4.9 Mbit (140 × 36-Kbit blocks, as specified by AMD) | FIFOs, local buffers and small lookup structures |
| DSP slices | 220 | Multiplication and multiply-accumulate operations where appropriate |

### LUTs

LUTs implement combinational logic. They may be used for event decoding, control decisions, address generation, comparison and selection logic. A large or deeply nested combinational path can affect timing, so logic utilization must be considered together with critical-path delay and routing.

### Flip-flops

Flip-flops store state between clock edges. They are used for pipeline registers, state machines, counters, status registers and intermediate results. Registering long combinational paths can improve timing, but additional pipeline stages can increase event latency and consume more registers.

### Block RAM

BRAM is embedded memory in the PL. It is suitable for local FIFOs, temporary buffers, small tables and other structures that benefit from local FPGA access. Its capacity is limited compared with external DDR3, so it should not be assumed that the complete order book can fit in BRAM.

### DSP slices

DSP slices provide dedicated arithmetic resources, including multiplication and multiply-accumulate operations. They may be used for analytics or other arithmetic-heavy functions. Not every multiplication must map to a DSP; synthesis results depend on operand width, coding style, timing requirements and resource constraints.

### Resource planning

Synthesis and implementation reports must be used to measure LUT, FF, BRAM and DSP utilization. Low utilization in one resource does not prove timing closure or high performance. Timing, routing, memory access and the overall data path must also be evaluated.

## 2.5 External Memory and Board Peripherals

### 2.5.1 DDR3 SDRAM

The Arty Z7-20 includes 512 MB of DDR3 memory connected to the Zynq PS DDR controller. Digilent specifies a 16-bit memory bus operating at 525 MHz (1050 MT/s).

Potential project uses include:

- Runtime input and output buffers.
- Larger order-book data structures, subject to the final data layout.
- DMA transfer buffers.
- Test data and processing results while the system is running.

The bus rate can be used to calculate a theoretical interface bandwidth, but it must not be treated as guaranteed application throughput. Actual usable bandwidth depends on transaction sizes, access patterns, controller scheduling, arbitration, refresh, competing masters and software overhead.

### 2.5.2 QSPI Flash

The board provides 16 MB of Quad-SPI flash. It is non-volatile storage and can be used for FPGA configuration and boot components, depending on the selected boot-image layout and boot configuration.

QSPI flash is not intended to hold frequently updated, active order-book records. The initial development flow may use JTAG programming; a QSPI boot flow can be introduced when it is useful.

### 2.5.3 microSD Card

The board provides a microSD interface through the Zynq PS SD/SDIO controller. A microSD card may be used for Linux boot, persistent test datasets, logs and configuration files.

A microSD card is optional for the initial bare-metal bring-up. It is a persistent storage device, not a substitute for DDR3 or BRAM as active high-speed processing memory.

### 2.5.4 Ethernet

The board provides Gigabit Ethernet connected to the Zynq PS Ethernet controller through the board's Ethernet hardware.

For the embedded-feed stage, the ARM PS is the proposed initial location for UDP multicast reception, MoldUDP64 parsing and sequencing, ITCH 5.0 parsing, selected-instrument filtering and normalized-event generation. The PL receives normalized events; it does not parse the raw network stack in the initial architecture.

For functional development, the same board Ethernet interface is selected
for a TCP connection from the Ubuntu PC to an ARM test application. The
ARM validates the uploaded test-vector file (format/version, event count,
payload length and integrity value), stages the normalized events in
DDR3, and then configures DMA to submit them to the PL. TCP is used for
this controlled test-data transfer because it provides a reliable
byte-stream transport and sender backpressure. This development path is
separate from live UDP multicast reception; the two source modes must
not submit events concurrently.

A nominal 1-Gbit/s Ethernet link has a raw line rate of 125 MB/s before Ethernet, IP, UDP and application overhead. The actual ITCH wire rate depends on the number of feed messages, their message-type mix, MoldUDP64 packet aggregation and network overhead. It must be calculated from the actual feed traffic, not from the 59-byte normalized FPGA event image, because that image is an internal representation rather than the raw on-wire ITCH message.

This is a feasibility item for the SRD's 10-million-events/s stretch goal. The `D` Delete Order message is a 19-byte ITCH message that maps to a normalized book event; `B` Broken Trade is also 19 bytes but is sequence-accounted and skipped, not normalized. At 10 million 19-byte source messages per second, the ITCH payload alone would be 190 MB/s, before MoldUDP64, UDP/IP and Ethernet overhead. This is an ingress feasibility bound for a message-rate workload, not a claim that every such source message becomes a book event. This already exceeds a 1-Gbit/s link's 125 MB/s raw line rate. Other selected message types are larger, and the full multicast feed may also contain messages for other instruments. Therefore, the 10-million-events/s stretch target must be treated as an FPGA processing/benchmark target using an appropriate buffered source unless a higher-bandwidth ingress path is provided; Gigabit Ethernet on this board cannot be assumed to deliver that live event rate. The actual message mix and full-feed rate must still be measured or obtained from the provider.

### 2.5.5 USB, JTAG and UART

The board's USB and programming/debug connections support development activities. The project may use:

- JTAG for FPGA programming and hardware debug.
- UART for serial console output and bare-metal diagnostics.
- USB host capability for supported external peripherals, where needed.

JTAG and UART serve different purposes: JTAG is used for device programming/debug, while UART is commonly used for serial text communication and diagnostics.

### 2.5.6 Other Board Interfaces

The Arty Z7-20 provides additional board-level interfaces and I/O, such as Pmod connectors, GPIO, switches, buttons and LEDs. These can support peripheral experiments, simple status indication and debugging.

For example, LEDs may be assigned to high-level states such as accelerator busy, processing complete or error detected. Such assignments are implementation details and have not yet been finalized.

---

# 3. Hardware Selection and Design Rationale

This section records why the current platform and architectural direction are appropriate for the project, what alternatives exist, and what trade-offs must be considered. A selection is not considered proven merely because it appears in this section; it must be verified against requirements and implementation results.

## 3.1 Development Board Selection

**Selection:** Digilent Arty Z7-20 with the Zynq-7020 SoC.

### Development Board Rationale

The project needs both software-controlled system functions and custom hardware processing. The Arty Z7-20 integrates an ARM-based PS and an FPGA PL in one device, allowing the software and accelerator to communicate through the Zynq PS-PL interfaces.

The board also provides external DDR3 memory for larger runtime data and standard development interfaces for programming, debugging and embedded-system experiments.

### Advantages

- Integrated ARM processor and FPGA fabric.
- PS-managed DDR3 memory accessible to PL masters through supported interfaces.
- FPGA resources for custom event-processing datapaths and local buffering.
- Ethernet, USB, microSD, JTAG and UART-related development facilities.
- A practical platform for progressing from a controlled test setup to an embedded system.

### Trade-offs and limitations

- The XC7Z020 has finite LUT, FF, BRAM and DSP resources.
- On-chip BRAM capacity is much smaller than external DDR3 capacity.
- DDR3 access introduces latency and shared-memory bandwidth constraints.
- The board is a development platform; results must be measured on the implemented design rather than inferred from headline device specifications.

### Development Board Verification

The selected platform will be evaluated through synthesis and implementation reports, timing analysis, DMA and memory tests, and end-to-end throughput and latency measurements.

## 3.2 Processing Platform Selection

**Selection:** Use both the ARM Processing System and FPGA Programmable Logic in the Zynq-7020.

### PS/PL Partition Rationale

The ARM processor is suited to software-oriented feed handling, protocol parsing, system control and recovery coordination. The FPGA fabric is suited to a dedicated, ordered event-processing datapath and hardware analytics. The integrated Zynq device provides a common platform for these responsibilities, while AXI interfaces provide the control and data paths between PS and PL.

### Proposed responsibility split

| Processing System (ARM) | Programmable Logic (FPGA) |
|---|---|
| UDP multicast reception in the embedded-feed phase | Accept normalized events at the defined AXI4-Stream interface |
| MoldUDP64 framing, session handling and feed-wide sequence tracking | Validate normalized event framing and event fields |
| ITCH 5.0 parsing, message-length and encoding validation | Preserve selected-event order and commit events in that order |
| Current-day Stock Locate mapping and selected-instrument filtering | Order lookup and displayed order-book updates |
| Normalize ITCH messages into the 465-bit logical event contract | Price-level aggregation, best bid/ask and selected analytics |
| Maintain feed/test-source state and DDR event buffers | Maintain the displayed book; produce book status and ordered processing-progress indications |
| Coordinate re-request, snapshot/recovery, runtime instrument switching and `BOOK_VALID` invalidation requests | Maintain and report PL-owned `BOOK_VALID`; expose processing errors, ordered progress and coherent book status |
| Host communication, configuration, logging and performance reporting | Expose control/status registers and performance counters |

### Development-stage interpretation

In Phase 1, a test harness and Python reference model generate normalized events. The ARM software can initially load normalized test batches; full UDP/MoldUDP64/ITCH parsing is not required to prove the FPGA event-processing datapath. In the later embedded-feed stage, the ARM performs the protocol-processing duties above. In both cases, the PL sees the same versioned normalized-event contract.

### Alternatives and trade-offs

- **ARM-only processing:** easier to develop, debug and modify; retained as a software reference/baseline where practical.
- **Standalone FPGA:** enables a fully custom datapath but requires separate control/host infrastructure.
- **Integrated ARM + FPGA:** supports a clear feed-software/hardware-processing split, but introduces AXI, DMA, buffering, coherency, sequencing and recovery integration work.

### PS/PL Partition Verification

Verify the PS parser and normalized-event producer independently. Feed identical normalized event vectors to the Python reference model and PL. Confirm that the PL applies events in the same order and produces equivalent book and analytics state. Measure feed processing, PS–PL transfer and accelerator processing separately.

## 3.3 Memory Architecture Selection

**Agreed project decision:** Place both the order-record pool and the
price-level-record pool in DDR3 from the beginning. Keep the two hash
bucket-head tables in BRAM. Keep global book metadata in PL registers.

### Selected organization

| Structure | Location | Initial size |
|---|---|---:|
| Order records | DDR3 | 1,024 × 32 bytes = 32 KiB |
| Price-level records | DDR3 | 1,024 × 32 bytes = 32 KiB |
| Order-ID bucket table | BRAM | 2,048 × 11 bits |
| Price-level bucket table | BRAM | 2,048 × 11 bits |
| Global list/free-list pointers and counts | PL registers/flip-flops | Small fixed set |
| Event and forwarding buffers | BRAM/registers | Provisional queue/buffer depths |
| ARM software buffers | PS-managed DDR3 | Feed-recovery and host/test buffers; allocated separately from PL order-book record pools |

The selected record pools occupy 64 KiB of logical record storage. Both
record types use fixed 32-byte slots, aligned to 32-byte boundaries.
Each record is transferred as four 64-bit AXI data beats.

The two 2,048-entry bucket tables each store 11-bit record pointers.
Together they require 45,056 logical bits (5.5 KiB), excluding
implementation-specific BRAM granularity and port/banking overhead.

### Rationale and trade-offs

The project deliberately starts with DDR3 for both record pools so a
later capacity increase does not require moving the record representation
from BRAM to DDR3. This choice accepts DDR access latency and makes
forwarding, dependency handling and memory transaction scheduling
central parts of the PL architecture.

BRAM is retained for bucket-head lookup and local pipeline structures.
A BRAM cache for records is not part of the baseline; it may be
considered only after measurement demonstrates useful locality.

The 4,096-order stretch goal requires a separate capacity/resource
review. It may require wider pointer fields, more records, more buckets
and updated forwarding capacities. The initial pointer encoding and
pool sizes must not be described as stretch-ready without that review.
## 3.4 Data Transfer Architecture Selection

**Selected architecture direction:** Keep the MM2S normalized-event DMA
separate from the dedicated PL memory master used for random order-book
record access. Initial PL-to-ARM progress/status observation uses the
coherent AXI4-Lite snapshot bank.

### Event DMA and status observation

AXI DMA is the candidate for moving normalized event batches from DDR3
to the PL (MM2S). Initial progress, error and coherent book-status reads use the AXI4-Lite snapshot/status interface; S2MM export is optional future scope. The 256-bit event stream, its two-beat event frame and exact
`TKEEP`/`TLAST` rules are defined in `market_data_protocol.md` v1.3.

The candidate 64-byte DMA staging slot contains the 59-byte canonical
event image plus five zero slot-padding bytes. A PL framing adapter
must remove/ignore slot padding and recreate the protocol's per-event
two-beat frame. The DMA batch transfer boundary must not be assumed to
equal an individual event boundary.

### Order-book record memory master

The order and price-level record pools are accessed by a dedicated PL
AXI memory master through a PS HP path. This record-access master uses a
64-bit AXI data width and burst-capable transactions. It supports up to
four outstanding reads and four outstanding writes as provisional
limits. One 32-byte record uses four 64-bit beats.

The record master and AXI DMA are logically separate PL-side memory
masters. They may share an HP/interconnect path or use distinct HP
ports; the exact Vivado topology remains an implementation item. In
either case, they share the PS DDR controller and compete for its
bandwidth.

### Rationale and verification

The ARM should prepare and manage buffers rather than copy each payload
word through software. The dedicated record master provides the
order-book engine with direct DDR access, while DMA handles bulk
normalized-event ingress.

Verify:
- Event-data integrity and exact per-event framing.
- AXI4-Lite snapshot consistency, ordered progress-watermark semantics and error/status readout.
- 256-bit DMA stream width and memory-side width-conversion topology.
- 64-bit record-master path through the selected HP interface.
- Four-beat record accesses, 32-byte alignment and AXI response routing.
- Interaction between DMA traffic and random record traffic under
  sustained load.
- Buffer ownership and cache coherency for PS-managed DMA regions.

Simple/Direct Register DMA mode remains the proposed first bring-up
mode. Scatter-gather may be evaluated later when batch sizes and
software overhead are measured.
## 3.5 FPGA Processing Interface Selection

**Protocol-defined data interface:** AXI4-Stream with 256-bit `TDATA` for normalized events, using the serialization and byte-lane mapping in `market_data_protocol.md` v1.3. AXI4-Lite is proposed for control/status. Memory-mapped AXI is used by DMA to access DDR3 buffers.

### Logical event and serialized image

The normalized event is a 465-bit logical payload, `event_payload[464:0]`. The protocol serializes it most-significant-byte first into a 59-byte image by appending seven zero padding bits after logical bit 0, producing a 472-bit serialization container. This 59-byte canonical event image is the interface contract; it is not the raw ITCH message.

### 256-bit AXI4-Stream framing

The protocol defines two 256-bit beats per event:

| Beat | Event bytes | Valid bytes | `TKEEP` | `TLAST` |
|---|---|---:|---|---:|
| 0 | Serialized bytes 0–31 | 32 | `0xFFFFFFFF` | 0 |
| 1 | Serialized bytes 32–58 | 27 | `0x07FFFFFF` | 1 |

Byte lane 0 is `TDATA[7:0]`, lane 1 is `TDATA[15:8]`, and so on. The first serialized byte is placed in the least-significant byte lane. On beat 1, lanes 27–31 are invalid and must be driven to zero. The seven logical padding bits and the five unused byte lanes must be zero.

A transfer is accepted on a rising clock edge when `TVALID && TREADY`. While `TVALID=1` and `TREADY=0`, the producer must hold `TDATA`, `TKEEP`, `TLAST` and `TVALID` stable. `TLAST` marks the end of each normalized event frame under this project contract; it is not a batch-size indicator.

### DMA batching/framing integration issue

The protocol defines `TLAST` at the end of every event, but a DMA transfer may cover a batch containing multiple events. The architecture must explicitly recreate event-level boundaries when feeding a batch through DMA. Candidate approach for evaluation: store each 59-byte canonical image in a 64-byte-aligned DMA slot, transfer multiple slots as a batch, and use a PL event-framing adapter to discard/mask the five slot-padding bytes, generate the defined second-beat `TKEEP`, and assert `TLAST` for each event. The 64-byte slot is a proposed memory-staging format; it does not change the 59-byte canonical serialized image. Another option is per-event transfer framing, but descriptor/setup overhead must be measured. Do not assume that the DMA's batch transfer boundary automatically satisfies the per-event protocol contract.

### Control and report interfaces

- **Accelerator AXI4-Lite:** PL-owned control, configuration, `BOOK_VALID`, status, error codes, counters, recovery state and progress/status access. ARM-owned `FEED_VALID` and `TEST_SOURCE_VALID` are software validity states, not PL registers in this accelerator bank.
  Operational status also includes `ACTIVE_MODE`, `SYSTEM_READY`, `INIT_DONE`, reset/quiesce/recovery state and ARM-owned `TEST_SOURCE_VALID` for functional-test mode. `TEST_SOURCE_VALID` is not a normalized-event field and is not a substitute for live `FEED_VALID`.
- **PL-to-ARM status path:** ordered progress watermarks, error context and coherent book-status snapshots are exposed through the AXI4-Lite status/snapshot interface. A bulk S2MM status-export path is not required by the initial six-operation baseline and would need a separately approved interface revision.

### Backpressure and buffering

The PL must apply stream backpressure when its event pipeline or internal buffers cannot accept another beat. FIFOs absorb temporary bursts but cannot solve a sustained input/processing rate mismatch. If the upstream feed cannot be paused, the ARM must buffer within a bounded recovery queue, detect overflow and invalidate affected state rather than silently drop events.

The event pipeline uses an in-order event-tracking queue. The current
provisional depth is 16 entries. The PL may keep multiple events in
flight, but complete logical publication and retirement remain in
acceptance order. The detailed event state, publication watermark,
forwarding logic and hazard rules are defined in
`order_book_design.md`.

## 3.6 Clock and Timing Strategy

**Current direction:** Define clock domains explicitly, constrain the implemented clocks, and use CDC mechanisms whenever data or control crosses asynchronous clock domains.

### Clock frequency and period

Clock frequency and clock period are related by:

$$
T = \frac{1}{f}
$$

For example, a 100 MHz clock has a 10 ns period. This is an illustrative example only; the accelerator's actual target frequency has not yet been finalized.

### Timing closure

The design must meet setup and hold timing requirements for all properly constrained paths. Vivado timing reports will be used to examine:

- WNS (Worst Negative Slack).
- TNS (Total Negative Slack).
- Critical paths and path delay.
- Hold timing.
- Unconstrained paths and clock definitions.

Positive setup slack means the analyzed path meets its required setup time; negative setup slack indicates a timing violation. Positive WNS and zero TNS indicate that the analyzed setup paths meet their timing requirements, but do not by themselves prove that the complete design is functionally correct or that all clocks and paths have been constrained.

### Pipeline strategy

Pipelining may divide long combinational paths into shorter stages and improve the maximum achievable clock frequency or initiation interval. It can also increase event latency and register usage. The design must distinguish:

- **Latency:** time from accepting an event to producing its result.
- **Initiation interval (II):** number of clock cycles between accepting consecutive events.
- **Throughput:** number of events processed per unit time.

A pipeline can have several cycles of latency while accepting one event every cycle once filled, provided the architecture and data dependencies allow it.

### Clock-domain crossing

Different parts of the system may use different clocks. Signals must not be transferred directly between unrelated clock domains without an appropriate CDC technique.

- A two-flip-flop synchronizer is commonly used for a single-bit control/status signal.
- A multi-bit data stream generally requires a suitable CDC structure, such as an asynchronous FIFO, rather than independent synchronizers on each bit.
- Reset assertion and deassertion must be designed for each relevant clock domain; reset release should be synchronized as required by the design.

The actual number of clock domains and their frequencies will be determined from the Vivado block design and timing requirements. Example frequencies used during learning exercises are not project clock specifications.

## 3.7 Design Trade-offs and Current Decision Summary

| Design area | Current direction | Rationale | Status |
|---|---|---|---|
| Development board | Digilent Arty Z7-20 | Integrated ARM PS and FPGA PL, DDR3 and development interfaces | Selected |
| Processing platform | ARM PS + FPGA PL | Software feed handling and dedicated hardware book processing | Agreed |
| Order records | DDR3, fixed 32-byte records | Start with final external-memory placement | Selected |
| Price-level records | DDR3, fixed 32-byte records | Same placement as order records | Selected |
| Hash bucket tables | Two 2,048-entry BRAM tables, 11-bit pointers | Small local bucket-head lookup | Selected |
| Global book metadata | PL registers/flip-flops | Local control state and list/free-list metadata | Selected |
| Record memory master | Dedicated 64-bit PL AXI master via PS HP | Random order/price record access | Selected direction; Vivado topology to verify |
| Bulk event movement | AXI DMA MM2S | Move normalized-event batches from DDR3 to PL | Proposed component |
| Initial DMA mode | Simple/Direct Register | Easier first bring-up and debugging | Proposed first stage |
| Control interface | AXI4-Lite | Register-based configuration, validity and status | Agreed direction |
| Event interface | 256-bit AXI4-Stream; two beats per event | Implements the `market_data_protocol.md` v1.3 normalized frame | Protocol-defined |
| Event pipeline | Multiple events in flight, in-order publication/retirement | Overlap independent work while preserving state order | Selected direction |
| Forwarding | Separate order/level full-record buffers plus bucket-head buffers | Avoid stale reads and preserve versions | Selected direction; 16 entries each provisional |
| AXI transaction concurrency | Up to four reads and four writes | Permit outstanding memory operations | Provisional limit |
| Clock strategy | Explicit constraints and CDC design | Timing closure and safe crossings | Required; exact clocks TBD |
| BRAM record cache | Not in baseline unless measurement justifies it | Avoid premature cache-coherency complexity | To be evaluated |
# 4. Overall System Architecture

## 4.1 High-Level Architecture

The architecture separates feed/protocol handling from the FPGA event-processing engine. In Phase 1, normalized events are generated by a PC/Python test harness and transferred to the ARM test application over Ethernet TCP. The later embedded-feed stage adds live UDP/MoldUDP64/ITCH processing on the ARM. Both modes use the same normalized-event interface to the PL.

```text
          PC / Python Test Environment
     (normalized test vectors + reference model)
                         |
             Ethernet TCP to ARM test application
                         |
                         v
+-------------------------------------------------------------+
|                       Zynq-7020 SoC                         |
|                                                             |
|  +----------------------------+                             |
|  | Processing System (ARM)    |                             |
|  |                            |                             |
|  | Phase 1: TCP test application|                             |
|  | Later: UDP / MoldUDP64     |                             |
|  | ITCH parser + sequencing   |                             |
|  | instrument filtering       |                             |
|  | normalization              |                             |
|                            |                             |
|  +--------------+-------------+                             |
|                 | DMA AXI4-Lite control                      |
|                 v                                           |
|            +-----------+       DDR3                         |
|            | AXI DMA   |<----- MM2S event-staging buffers    |
|            +-----+-----+                                     |
|                  | 256-bit AXI4-Stream                       |
|                  v                                           |
|       +--------------------------+                           |
|       | Event framing / adapter  |                           |
|       +-------------+------------+                           |
|                     | per-event AXI4-Stream frames           |
|                     v                                        |
|  +------------------------------------------------------+    |
|  | Programmable Logic (PL)                              |    |
|  | Ordered normalized-event processing                  |    |
|  | Displayed order book + book analytics                    |    |
|  | BOOK_VALID + ordered book progress / status              |    |
|  +-----------------------+------------------------------+    |
|                          | AXI4-Lite snapshot/status path       |
+--------------------------+-------------------------------------+
                           v
                 ARM status-snapshot handling / host app
```

The simplified drawing shows the event-stream and snapshot/status return paths. A separate PS `M_AXI_GP` control path reaches the accelerator's AXI4-Lite register slave for configuration, commands and live status/error-register access; it is distinct from the AXI DMA `S_AXI_LITE` control path. Both control paths use the PL AXI interconnect/SmartConnect topology defined in Section 7.

**Control-path detail (separate from the DMA register bank):** `PS M_AXI_GP → AXI control interconnect → Accelerator AXI4-Lite slave`. The DMA path is `PS M_AXI_GP → AXI control interconnect → AXI DMA S_AXI_LITE`; neither register bank is an alias for the other.

A dedicated 64-bit PL AXI memory master also accesses the DDR3 order and
price-level record pools through a PS HP path. This record-access master
is separate from the AXI DMA MM2S event-ingress path. Both share DDR
controller resources. The PL record-access path is not shown in full
detail in this simplified top-level diagram.

The drawing is logical, not a finalized Vivado block design. It does not fix the AXI clock frequencies, exact HP port, width converter configuration, DMA mode, optional future status-export format or buffer sizes.

## 4.2 Phase 1: Functional Baseline

The first implementation will use bare-metal ARM software to configure and control the accelerator. A PC/Python environment will generate test data and provide a reference result for comparison.

The initial objective is to verify that the PL processes the defined normalized event records correctly. The first implementation should favour clarity and debuggability over aggressive parallelism.

## 4.3 Phase 2: Embedded-System Extension

The embedded-system stage adds live market-data reception through the board's Ethernet interface. The selected application feed is Nasdaq TotalView-ITCH 5.0 over MoldUDP64/UDP multicast, as defined in `market_data_protocol.md` v1.3. The ARM PS handles packet reception, protocol/session/sequence processing, ITCH parsing, instrument filtering, normalization and recovery coordination. It passes only the six supported normalized book operations (465-bit logical events) to the PL using the specified 256-bit AXI4-Stream framing.

The software platform (bare-metal or Linux), network-stack implementation, provider service configuration and operational recovery endpoints remain to be evaluated or confirmed. The feed protocol itself is no longer an open selection.

## 4.4 Phase 3: Optimization

Optimization will be based on measurements. Candidate improvements include pipeline restructuring, more efficient DDR access, buffering changes, BRAM-based lookup structures or caching, scatter-gather DMA, and parallel internal operations. Any parallel implementation must preserve in-order event publication and retirement and the progress-watermark semantics required by `market_data_protocol.md` v1.3.

No optimization should compromise event ordering, order-book consistency or recovery correctness.

---

# 5. Processing System Architecture

## 5.1 PS Responsibilities

The PS performs protocol handling, system control, DMA/buffer management and coordination with the host application.

In the Phase 1 test stage, responsibilities include:
- Initialize the processing system and required peripherals.
- Obtain normalized test vectors from the PC/test harness.
- Prepare normalized-event buffers in DDR3 according to the canonical serialization/staging format.
- Configure MM2S DMA operations and manage buffer ownership; optional future S2MM status export is outside the initial baseline.
- Handle MM2S DMA interrupts/status and read PL progress/error/book-status snapshots over AXI4-Lite.
- Compare the PL order book and analytics against the Python reference model.
- Capture latency, throughput, counters and diagnostic information.

In the embedded-feed stage, the ARM additionally:
- Receive UDP multicast datagrams.
- Validate MoldUDP64 framing, session and packet sequence.
- Track sequence continuity for the entire feed before instrument filtering.
- Parse and validate ITCH 5.0 messages, including message-type-specific lengths and fields.
- Maintain the current-day Stock Locate-to-symbol mapping.
- Filter the selected instrument only after feed-wide sequence accounting.
- Convert applicable messages to the normalized event contract.
- Maintain feed-sequencing and recovery context in DDR, including feed/session identity, source sequence positions and selected-instrument replay metadata. Do not perform Match Number ledger lookup or trade-reversal processing.
- Coordinate re-request, snapshot synchronization, non-book message skip boundaries and instrument switching.

The ARM owns `FEED_VALID` because it owns feed/session continuity. The ARM must preserve selected-instrument event order when submitting events to the PL. Filtered events for other instruments can create gaps in the source MoldUDP64 sequence values seen by the PL; those gaps are not, by themselves, evidence of missing selected-instrument events.

## 5.2 Bare-Metal First Stage

Bare-metal software is proposed for the initial stage because it provides a relatively small software environment and direct control over peripheral initialization, DMA and interrupt handling. It can reduce the number of software layers during initial hardware debugging.

This does not establish that bare-metal is the final software platform. Linux may be evaluated when networking, file-system support, application integration or operational requirements make it useful.

## 5.3 Software and Accelerator Ownership

The ARM software owns system-level control and buffer scheduling. The FPGA accelerator owns the hardware processing operation while a submitted batch is active. Buffer ownership must be explicit so that software does not modify a buffer while DMA or the accelerator is using it.

The exact software module structure, execution model, DMA buffer lifecycle, cache-synchronization policy and runtime selection are specified or tracked in `software_architecture.md` v0.6.

---

# 6. Programmable Logic Architecture

## 6.1 PL Responsibilities

The PL implements the normalized-event processing engine. It does not
parse UDP, MoldUDP64 or raw ITCH message framing in the initial
architecture.

```text
256-bit AXI4-Stream Event Interface
              |
              v
       Event Frame Validator
              |
              v
       16-entry Event Tracker
              |
              v
        Read-only Lookup
       /              \
      v                v
 Order-ID Lookup  Price-Level Lookup
   (DDR/BRAM)        (DDR/BRAM)
       \              /
        v            v
      Dependency / Hazard Check
              |
              v
      Ordered Resource Reservation
              |
              v
        Event Preparation
              |
              v
    Four Forwarding Structures
  (Order / Level / Bucket / Bucket)
              |
              v
     Event-Level Publication
              |
              v
     DDR Writeback / Tracking
              |
              v
       In-Order Retirement
              |
        +-----+------+
        |            |
        v            v
   Book Analytics  Coherent Status Snapshot
```

PL responsibilities:
- Accept and validate normalized event frames.
- Implement `ADD`, `CANCEL`, `DELETE`, `EXECUTE`,
  `EXECUTE_WITH_PRICE` and `REPLACE` for the first book-focused
  milestone.
- Maintain order-ID and price-level hash structures.
- Maintain FIFO time priority and sorted price levels.
- Use DDR3 record pools with BRAM bucket tables.
- Track multiple in-flight events while preserving dependencies.
- Publish complete logical event updates in acceptance order.
- Retire events in acceptance order after required DDR writes and internal completion conditions.
- Apply backpressure rather than dropping events.
- Report `BOOK_VALID`, progress watermarks, errors, counters and displayed-book status.

The order-book structures and pipeline semantics are defined in
`order_book_design.md`.
## 6.2 Order-Book Data Organization

The PL maintains two 1,024-record DDR pools, each record 32 bytes:
- Order-record pool.
- Price-level-record pool.

The order record contains the 64-bit order ID, 32-bit price, 64-bit
remaining quantity, side, price-level pointer, FIFO links, order-hash
links, free-list link and state.

The price-level record contains side, price, 64-bit aggregate quantity,
11-bit order count, FIFO head/tail, price-hash links, sorted-list links,
free-list link and state.

The order-record and price-level-record pools are separate from their
BRAM bucket tables. Two BRAM tables each contain 2,048 11-bit bucket
heads.

The normalized event quantity remains 32 bits. The PL zero-extends it
into 64-bit internal remaining-quantity and aggregate fields. The
normalized payload and 59-byte serialization are not changed.

The order-ID hash table uses XOR folding of the 64-bit order ID into an
11-bit bucket index. The price-level hash combines the 1-bit side and
32-bit price into a 33-bit key and XORs three 11-bit chunks. Both use
2,048 buckets, separate chaining and sequential chain traversal.
Distribution and maximum chain length must be measured.

The BUY and SELL price levels are stored as separate sorted doubly
linked lists: BUY descending, SELL ascending. Each level contains a
doubly linked FIFO queue of orders, with head as oldest and tail as
newest.

The exact bit slices, pointer sentinel, record address calculations and
event operations are specified in `order_book_design.md`.
## 6.3 Initial Sequential Baseline

The first functional RTL milestone should apply one event at a time in
feed order and establish a complete correctness baseline. It verifies
record storage, hash chains, price-level lists, per-price FIFO queues,
aggregates and the six book operations against the Python reference
model.

This sequential implementation is a verification milestone, not the
selected final pipeline architecture. The selected design direction
allows multiple events in flight after the individual structures and
event transitions have been verified.
## 6.4 Pipeline and Dependency Handling

**Selected design direction:** Multiple events may be in flight, with
hazard detection and forwarding. The architecture uses a central
16-entry event-tracking queue (provisional) and in-order publication and
retirement.

Four forwarding structures are defined:
- 16-entry order-record forwarding buffer containing full record images.
- 16-entry price-level-record forwarding buffer containing full record
  images.
- 16-entry order-hash bucket forwarding buffer containing bucket index
  and new head pointer.
- 16-entry price-level-hash bucket forwarding buffer containing bucket
  index and new head pointer.

The forwarding entries are separately allocated for each pending event
version. Parallel associative search chooses the newest applicable
published version older than the requesting event. If no matching
version is available, the corresponding DDR/BRAM state may be read,
provided no older in-flight event can still change the requested
location.

Each event has a logical publication barrier. It is not published until
all its order-record, price-level-record, bucket-head and global metadata
updates are prepared and visible as one coherent transition to younger
dependent events. Publication is distinct from retirement: the event
retires only after all required state-changing memory writes have
completed successfully and the event-specific internal completion
conditions are satisfied. Retirement does not depend on a report or
S2MM transfer.

Read-after-write dependencies are resolved by forwarding or stalling.
The entry cannot be released merely because its write was issued; its
DDR/BRAM write must complete successfully and no unresolved younger
dependency may still require the version.

The detailed event tags, tracker fields, buffer lifecycle, same-record
write ordering and failure handling are specified in
`order_book_design.md`.
## 6.5 Parallelism Strategy

The selected design permits multiple events in flight but does not
permit out-of-order logical state publication or retirement.

The initial lookup engines retain one outstanding lookup each:
- One outstanding order-ID lookup.
- One outstanding price-level lookup.

This is compatible with multiple events being in flight at different
pipeline stages, but it constrains lookup concurrency and may limit
throughput. It must be measured before increasing the number of
concurrent lookup contexts.

The order-record and price-level-record read paths use round-robin
arbitration. The write paths use separate round-robin arbitration.
There are up to four outstanding DDR reads and four outstanding DDR
writes overall (provisional limits). Read and write issuance can
progress independently, subject to same-record hazards and shared DDR
controller arbitration.

Any future additional lookup engines or parallel lanes must preserve
event dependency, publication and retirement order.
## 6.6 Order Lookup Structures

The selected baseline uses two separate hash tables.

### Order-ID lookup
- Key: unsigned 64-bit ITCH Order Reference Number.
- 2,048 BRAM bucket heads.
- 11-bit record pointers; NULL=1,024.
- XOR folding into an 11-bit bucket index.
- Separate chaining through `HASH_PREV`/`HASH_NEXT` in DDR order
  records.
- Sequential chain traversal.
- One outstanding lookup per lookup engine.

### Price-level lookup
- Key: `(SIDE, PRICE)`, 33 bits.
- 2,048 BRAM bucket heads.
- XOR of the three 11-bit key chunks.
- Separate chaining through `HASH_PREV`/`HASH_NEXT` in DDR
  price-level records.
- Sequential chain traversal.
- One outstanding lookup per price-level lookup engine.

The functions are expected to provide average-case lookup efficiency
only when their distribution is appropriate. No maximum chain length
is guaranteed. Representative and adversarial key sets must be tested.

Bucket-head forwarding is required because bucket entries in BRAM may
have pending updates. Record forwarding is required because collision
chains are stored in DDR records. Detailed hash and lookup rules are
specified in `order_book_design.md`.
# 7. AXI Interconnect Architecture

## 7.1 Purpose

The AXI interconnect connects PS and PL masters and slaves, routes memory-mapped transactions and provides the required access paths to control registers and system memory.

The final interconnect will be configured in the Vivado block design. Address assignments, data widths, clocking and the exact PS ports used must be recorded from the implemented design.

## 7.2 General-Purpose Interfaces

The Zynq PS provides General-Purpose (GP) AXI interfaces that allow the PS to act as a master and access memory-mapped slaves in the PL.

A typical proposed control path is:

```text
ARM Cortex-A9
      |
      v
PS M_AXI_GP0
      |
      v
AXI Interconnect / SmartConnect
      |
      v
AXI DMA S_AXI_LITE
```

This path allows ARM software to configure and read the status of the AXI DMA through its AXI4-Lite register interface.

## 7.3 High-Performance Interfaces

The Zynq-7000 PS provides four PL-facing High-Performance slave interfaces,
`S_AXI_HP0` through `S_AXI_HP3`. Each HP interface is configurable for a
32-bit or 64-bit data path. The project targets a 64-bit configuration
for the selected record-memory path; which HP port(s) are used and how
the masters are distributed between them remain Vivado implementation
decisions. These interfaces provide PL AXI masters access to the PS
memory system, including DDR3. [UG585: AXI_HP Interfaces](https://docs.amd.com/r/en-US/ug585-zynq-7000-SoC-TRM/AXI_HP-Interfaces);
[UG1165: Integrating AXI CDMA with the Zynq PS HP Slave Port](https://docs.amd.com/r/en-US/ug1165-zynq-embedded-design-tutorial/Integrating-AXI-CDMA-with-the-Zynq-SoC-PS-HP-Slave-Port).

The project has two logically distinct PL-side memory traffic classes:

1. **Bulk DMA traffic:** AXI DMA MM2S moves normalized-event batches
   from DDR buffers to the PL AXI4-Stream event interface. Initial PL progress,
   error and book-status reporting uses the AXI4-Lite snapshot/status bank.
2. **Order-book record traffic:** a dedicated PL AXI memory master reads
   and writes the order-record and price-level-record pools.

The record master uses a 64-bit AXI data width. A 32-byte record is
transferred in four 64-bit beats. It supports up to four outstanding
reads and four outstanding writes as provisional limits.

The two traffic classes may share one HP path through an interconnect
or use separate HP ports. The selected HP port(s), arbitration topology,
clocking and address widths must be recorded from the actual Vivado
block design. Both traffic classes ultimately share DDR controller
resources and must be benchmarked together.

A typical logical path is:

```text
AXI DMA memory master ----+
                         |
PL order-book AXI master-+--> AXI Interconnect / SmartConnect
                              |
                              v
                         PS HP interface(s)
                              |
                              v
                         DDR controller
                              |
                              v
                             DDR3
```

The PS–PL HP path must be configured and verified for the required
64-bit record-master width and any DMA width-conversion path.
## 7.4 Interconnect and AXI4-Stream

Memory-mapped AXI and AXI4-Stream are separate interconnect paths. The PS GP master path is proposed for AXI4-Lite control/status. PL DMA masters reach DDR3 through an HP port.

The protocol-defined event stream is 256 bits. AXI DMA PG021 requires each channel's AXI4-Stream data width to be less than or equal to its associated AXI memory-mapped data width. Therefore, the MM2S memory-mapped data width must be at least 256 bits for the 256-bit event stream; the same width relationship applies to S2MM if its stream is also 256 bits. [PG021: Field Descriptions](https://docs.amd.com/r/en-US/pg021_axi_dma/Field-Descriptions).

The selected Zynq HP interface is targeted at 64 bits. The proposed topology therefore requires a memory-mapped data-width conversion stage between the AXI DMA's configured memory interface (at least 256 bits for a 256-bit stream) and the 64-bit HP path. The dedicated record-memory master is 64-bit and is intended to use the 64-bit HP path directly or through a compatible interconnect. The exact converter/interconnect topology, achievable frequency, burst behaviour and resource use must be confirmed in Vivado and the implementation report.

The actual block design must record:
- The selected PS GP control port and address map.
- The selected PS HP port and 64-bit configuration.
- DMA memory-mapped widths and AXI4-Stream widths for both directions.
- The width converter/SmartConnect topology.
- Stream and memory clock connections, reset wiring and CDC behavior.
- Address assignments and interrupt connections.

AXI4-Stream transfers do not use memory addresses. The normalized-event stream additionally follows the two-beat, per-event `TLAST`/`TKEEP` contract in Section 3.5.

# 8. DMA Architecture

## 8.1 AXI DMA Role

The AXI DMA is proposed as the bulk data mover for the initial DDR3-to-PL MM2S normalized-event ingress path. Its configuration and channel status are accessed through the DMA IP AXI4-Lite interface. Ordered book progress, errors and coherent book status are initially exposed through the accelerator AXI4-Lite snapshot/status bank. A separate bulk S2MM status-export path is optional future scope and is not required for event publication or retirement.

The protocol requires a 256-bit AXI4-Stream event interface. For AXI DMA, the configured memory-mapped data width must be greater than or equal to the associated AXI4-Stream width. Therefore, MM2S requires a memory-mapped width of at least 256 bits for the 256-bit event stream. The selected Zynq HP path is targeted at 64 bits, so the proposed topology places an AXI memory-mapped width-conversion stage between the DMA memory interface and the HP path. The dedicated record-memory master remains a separate 64-bit PL memory master. The exact DMA configuration, converter/interconnect arrangement, and whether traffic is partitioned across one or more HP ports must be confirmed in the generated Vivado design and simulation.

## 8.2 MM2S Path

```text
DDR3 normalized-event batch buffer
       |
       v
AXI DMA M_AXI_MM2S (memory-mapped width >= 256 bits)
       |
       v
AXI DMA M_AXIS_MM2S (256-bit stream)
       |
       v
Event framing adapter / normalized-event validator
       |
       v
Ordered FPGA event-processing pipeline
```

The ARM serializes the 465-bit logical event according to `market_data_protocol.md` v1.3. The canonical image is 59 bytes. For an efficient batched staging layout, the current candidate is one 64-byte-aligned slot per event: 59 canonical bytes plus five zero slot-padding bytes. A PL adapter can consume two 256-bit beats per 64-byte slot, mask the five slot-padding bytes from the event output, apply `TKEEP=0x07FFFFFF` to the final event beat and generate `TLAST` after every event.

This 64-byte slot is only a proposed DMA memory layout. It must be verified against the ARM serializer and RTL golden vectors. The 59-byte canonical serialized event must remain unchanged. Do not rely on the MM2S DMA's batch transfer boundary to generate per-event `TLAST` automatically.

## 8.3 Optional Future S2MM Status Export (Not in Initial Baseline)

```text
FPGA report producer
  (ordered book-processing progress / status)
       |
       v
AXI4-Stream report interface
       |
       v
AXI DMA S_AXIS_S2MM
       |
       v
AXI DMA M_AXI_S2MM
       |
       v
width conversion / PS HP path
       |
       v
DDR3 report buffer
       |
       v
ARM book-progress/status consumer
```

If a future requirement approves bulk status export, its record semantics must include the required progress watermark, error context, book-validity state and diagnostic counters. The watermark must prove completion of the selected-instrument event range it identifies. This path is not required or assumed by the initial six-operation book-only baseline. If future requirements justify bulk status export, a separate interface revision must define its record semantics, stream width, packet boundaries, queue depth, ordering, overflow handling and interrupt/polling strategy. Any such records must remain distinct from DMA transfer-completion status.

## 8.4 DMA Control Interface

The ARM processor accesses DMA control/status registers through AXI4-Lite, typically routed from a PS GP master through the PL interconnect. The accelerator's own control/status registers may use a separate AXI4-Lite slave interface and address region.

Software configures buffer addresses and byte lengths, submits batch transfers, checks DMA completion/errors and manages buffer ownership. It consumes ordered book-progress/status information where that return path is implemented. Feed-sequence accounting for non-book source messages remains an ARM responsibility and does not depend on PL trade reports.

## 8.5 Simple Mode and Scatter-Gather Mode

### Simple/Direct Register mode

In this mode, software configures the source or destination address and transfer length for a transfer. It is proposed for the initial controlled bring-up because it minimizes descriptor-management complexity.

### Scatter-gather mode

In scatter-gather mode, DMA operations are described by memory-resident buffer descriptors. The DMA fetches descriptors and updates completion status as transfers are performed. Descriptor chains can support multiple queued transfers. The exact descriptor fields and requirements depend on the configured AXI DMA IP version and mode; see the [PG021 scatter-gather documentation](https://docs.amd.com/r/en-US/pg021_axi_dma/Scatter-Gather-Mode).

If scatter-gather is adopted, software and hardware must follow an explicit ownership protocol. Software must not modify a descriptor or buffer while the DMA owns it. Software may reuse it only after completion has been established and any required cache synchronization has been performed.

Cyclic operation may be evaluated for a continuous buffer ring, but cyclic descriptors do not remove the need for producer/consumer ownership tracking. The DMA must not overwrite a buffer that software or another processing stage is still using.

## 8.6 DMA Completion and Accelerator Completion

DMA completion and accelerator event-processing completion are distinct:
- MM2S completion means the configured input batch has been emitted by the DMA.
- AXI4-Stream handshake means an individual beat has been accepted.
- Event-processing completion means the corresponding normalized event has been applied to the PL state machine and its result/status has been determined.
- A progress/status indication confirms the corresponding book-processing completion state.
- The accelerator exposes distinct `LAST_ACCEPTED`, `LAST_PUBLISHED` and
`LAST_RETIRED` watermarks. An ordered progress watermark confirms
completion of all selected-instrument events through the specified
point; `LAST_RETIRED` advances only after that event's required writes
and required book-state write/completion conditions have succeeded.
- If an optional future S2MM status-export channel is approved, its DMA completion means only that the configured status record was written to DDR3; it does not replace `LAST_RETIRED`.

The ARM must not treat stream acceptance or MM2S completion as proof that an order-book update is committed. It uses the PL progress/status interface for that purpose. The ARM continues feed-wide sequence accounting independently of whether a source message maps to a normalized book event. Recognized non-book source messages are skipped after their framing and sequence position have been handled; no ledger lookup or reversal event is performed.

## 8.7 Buffer Management and Cache Coherency

The software must track buffer ownership and prevent CPU and DMA from using the same buffer incompatibly at the same time.

When a CPU data cache is enabled, the design must use the correct platform-specific cache maintenance or coherent DMA mechanism. Before DMA reads data written by the CPU, required clean/flush operations may be needed. Before the CPU reads data written by DMA, required invalidation or synchronization may be needed. The exact operations depend on the software environment, memory attributes and DMA mapping strategy.

For the initial bare-metal implementation, these details must be defined for the chosen BSP and memory configuration. If Linux is adopted later, the Linux DMA API must be used rather than passing arbitrary virtual addresses directly to the DMA engine.

## 8.8 Interrupts and Error Handling

DMA completion and error signals may be routed to the PS interrupt controller. The interrupt service routine should perform only the essential interrupt acknowledgement and status handling, then notify the main application or deferred processing path.

The detailed interrupt allocation and priority policy will be documented after the Vivado design and software platform are selected.

---

# 9. Memory Architecture

## 9.1 Memory Hierarchy Overview

| Memory | Location | Initial role |
|---|---|---|
| DDR3 | External board memory via PS DDR controller | 1,024 order records (32 KiB), 1,024 price-level records (32 KiB), MM2S event-staging buffers and test data |
| BRAM | Embedded in PL | Two 2,048-entry × 11-bit hash bucket tables, stream FIFOs, event tracking and forwarding buffers |
| PL registers/flip-flops | PL | Free-list/list heads and tails, counts, validity, event watermarks and control metadata |
| OCM | Inside PS | Small PS-side runtime uses where appropriate |
| QSPI flash | Board non-volatile memory | Boot/configuration storage |
| microSD | Removable board storage | Optional boot, test files, logs and persistent data |

The order and price-level pools intentionally use DDR3 from the initial
implementation. The two hash bucket tables remain in BRAM. Non-book ITCH messages are sequence-accounted by the ARM and are not forwarded to the PL.

The 4,096-order stretch goal requires a fresh resource and pointer-width
review; this initial memory map is sized for 1,024 orders and price
levels.
## 9.2 DDR3 Main Memory

DDR3 is the primary large-capacity memory resource available on the
board. The PS contains the DDR controller, and PL masters can access
system memory through supported PS-PL interfaces.

Selected runtime uses include:
- 1,024 × 32-byte order-record pool (32 KiB).
- 1,024 × 32-byte price-level-record pool (32 KiB).
- Normalized-event MM2S staging buffers.
- ARM feed-recovery, test-vector and diagnostic buffers.

Bulk PL-to-ARM S2MM status-export buffers are optional future scope and are not part of the initial memory map.

The two PL order-book record pools are fixed to DDR3 from the initial
implementation. Their addresses are supplied through the implemented
memory map; this architecture does not hardcode physical base addresses.

### Bandwidth considerations

The board's DDR3 interface is specified as 16 bits wide at 1050 MT/s.
Multiplying the data rate by the two-byte data width gives a theoretical
raw interface rate of approximately 2.1 GB/s before protocol and system
effects.

This number is not a guaranteed sustained bandwidth for the accelerator.
Random accesses, small transfers, read/write turnaround, arbitration,
refresh, other PS masters and DMA burst configuration can reduce
effective throughput.

The order-book record master and DMA traffic both consume DDR3
resources. Measure them together using the intended event mix and
book occupancy. The number and size of memory transactions per event
matter more than the headline DDR3 rate.
## 9.3 BRAM Local Memory

BRAM is embedded in the PL and is used for FPGA-local structures.

Selected initial uses include:
- 2,048-entry × 11-bit order-ID hash bucket-head table.
- 2,048-entry × 11-bit price-level hash bucket-head table.
- Event ingress/framing FIFOs.
- Event-tracking and forwarding buffers, subject to synthesis/resource
  mapping.
- Small local control and status memories where needed.

The two bucket tables contain 45,056 logical bits in total (5.5 KiB).
Actual BRAM primitive count depends on supported widths, depths, ports
and banking. The RTL inference and Vivado implementation must confirm
the intended memory structure.

A BRAM cache for DDR order/price records is not part of the initial
baseline. It may be considered only after the real access pattern and
DDR bottleneck have been measured.
## 9.4 Order-Book Storage Concepts

The detailed structures are specified in `order_book_design.md`.

The selected initial layout is:
- 1,024 order records in DDR3, fixed 32-byte stride.
- 1,024 price-level records in DDR3, fixed 32-byte stride.
- 2,048 order-ID bucket heads in BRAM, 11-bit pointers.
- 2,048 price-level bucket heads in BRAM, 11-bit pointers.
- Two sorted doubly linked price-level lists, BUY descending and SELL
  ascending.
- Doubly linked FIFO queues within each price level.
- Separate free lists for order records and price-level records.
- Global free-list heads, list heads/tails, active counts and validity
  metadata in PL registers.

The order-ID hash table uses 64-bit XOR-folded order identifiers and
separate chaining. The price-level table hashes `(SIDE, PRICE)` with
the selected three-chunk XOR function and separate chaining. Both use
sequential chain traversal. Hash distribution and worst-case chain
length are verification/performance measurements.

Each DDR record is 32 bytes and is accessed through a 64-bit PL AXI
memory master as four beats. Full-record writeback is used in the
initial forwarding design. A BRAM record cache is not part of the
baseline and may be considered only after performance measurement.
## 9.5 BRAM Cache — Optional Optimization

A BRAM cache for frequently accessed order records is an optimization to investigate after a correct baseline has been measured. It should not be added by assumption.

A cache may reduce repeated DDR3 accesses if the real access pattern has useful locality. However, it adds logic for tags or lookup, hit/miss handling, replacement, write policy and consistency.

If implemented, the cache design must define:

- How a cache hit is recognized.
- How data is fetched on a miss.
- How entries are selected for replacement.
- How dirty entries are tracked for write-back.
- When modified data is written to DDR3.
- What happens when a write-back fails.
- How cache state is handled during reset and recovery.

With write-through, the cache and backing memory are updated as part of each write operation. With write-back, the cache is updated first and the backing memory is updated later; a dirty indicator records that the cache contains a newer value. A dirty entry must be preserved if write-back fails and must not be evicted until the update is safely committed to backing memory.

Potential replacement policies include FIFO, LRU and LFU. Each has different hardware costs and workload behaviour. The best policy must be selected through measurement, not assumption.

## 9.6 Snapshot Loading

The protocol specifies that bulk snapshot loading uses a dedicated snapshot-loading interface or memory region, not the normal incremental event stream. The snapshot transfer must include an expected entry count and an integrity value. The ARM and FPGA independently calculate/check the agreed integrity value over the same defined fields.

The FPGA must keep `BOOK_VALID=0` while the snapshot is incomplete. It may assert `BOOK_VALID` only after:
1. The complete snapshot has been transferred and loaded.
2. The actual entry count matches the expected count.
3. The integrity check succeeds.
4. All required post-snapshot selected-instrument events have been applied contiguously and in order.

The project convention in `market_data_protocol.md` v1.3 treats the snapshot synchronization sequence as the last feed message already represented in the snapshot; the first subsequently applied message is therefore the next sequence. This must be confirmed against the actual provider recovery service before implementation. The snapshot entry layout, checksum algorithm/coverage, transfer framing, sequence cutover handshake and interruption/retry behavior remain open.

## 9.7 QSPI Flash and microSD

QSPI flash is non-volatile and may hold boot/configuration data. It is not intended for high-frequency updates to the active order book.

The microSD card may provide Linux boot files, datasets, logs and persistent configuration. Data required for active processing should be loaded into DDR3 or another suitable runtime memory before processing.

---

# 10. Market-Data Processing Data Flow

This section summarizes the hardware-facing flow. The complete end-to-end lifecycle—including PC test-vector upload, live-feed operation, startup, event processing, backpressure, recovery, reset/shutdown, mode switching and monitoring—is specified in `data_flow.md` v0.7. The data-flow document owns the cross-component lifecycle; this hardware architecture remains authoritative for board-level hardware topology and implementation constraints.

## 10.1 Input Event Flow

The external feed path and normalized-event path are distinct.

**Embedded-feed path (later phase):**
1. ARM receives UDP multicast datagrams.
2. ARM validates MoldUDP64 header/framing, session and message sequence.
3. ARM assigns consecutive feed sequence values to each ITCH message in a packet.
4. ARM performs feed-wide sequence handling before selected-instrument filtering.
5. ARM validates ITCH message type, exact length and field encoding.
6. ARM uses current-day Stock Directory mapping to filter the selected instrument.
7. ARM maps supported ITCH messages to the normalized event codes and 465-bit logical format.
8. ARM serializes the event using the canonical 59-byte MSB-first contract and submits it to PL in order.

**Phase 1 test path:** A PC/Python harness creates normalized event vectors. The test harness/ARM test application must use the same logical fields, byte serialization, byte lanes, `TKEEP` and event framing as the protocol specification, even though live UDP/MoldUDP64/ITCH reception is not yet required.

The PL does not parse raw Ethernet, UDP, MoldUDP64 or variable-length ITCH messages in the initial architecture.

## 10.2 Event Ordering and Consistency

The ARM owns MoldUDP64 feed sequencing and validates the complete feed
before filtering to one instrument. The MoldUDP64 sequence number is
assigned to every feed message, including messages for other
instruments and known messages that the project recognizes and skips.
Consequently, selected-instrument event sequence values may be
non-consecutive even when the feed is valid. The FPGA must not interpret
every numerical gap in the carried feed sequence as packet loss.

The ARM forwards selected-instrument events in feed order. The FPGA
uses a central 16-entry event-tracking queue (provisional). Multiple
events may be in flight, but the logical state transition order remains
strict.

The FPGA exposes three watermarks:
- `LAST_ACCEPTED`: latest event frame accepted at the stream ingress.
- `LAST_PUBLISHED`: latest contiguous event whose complete logical
  update is visible to eligible younger events.
- `LAST_RETIRED`: latest contiguous event whose required writes and
  event-specific internal completion conditions have succeeded.

The event-level publication barrier covers order records,
price-level records, hash bucket heads and global metadata. A younger
event must not consume a partial update from an older event. Forwarding
and hazard logic choose the newest applicable published version or
stall the dependent request.

The system exposes separate validity states:
- `FEED_VALID`: ARM-owned feed/session continuity.
- `BOOK_VALID`: PL-owned displayed-book correctness.

A feed gap or fatal state/memory fault invalidates the displayed book and requires recovery. The project has no separate trade-statistics validity domain.
## 10.3 FIFO and Backpressure

FIFOs and event/forwarding buffers absorb temporary differences
between producer and consumer rates. They do not solve a sustained
throughput mismatch.

The FPGA deasserts AXI4-Stream `TREADY` when it cannot safely accept
another event because of event-tracker capacity, forwarding-buffer
pressure, outstanding resource reservations or downstream backpressure.
While the producer holds `TVALID=1` and `TREADY=0`, it must keep
`TDATA`, `TKEEP`, `TLAST` and `TVALID` stable.

No accepted event may be silently dropped, overwritten or reordered.
The ARM must buffer the live feed within a bounded queue while the PL
is stalled. If the ARM-side queue overflows, feed/book continuity is no
longer guaranteed and recovery is required. When live-feed continuity is lost, the ARM requests book invalidation through the control interface; the FPGA remains the sole owner that clears and later restores `BOOK_VALID`.

Temporary resource pressure causes backpressure. Actual active-order
or price-level capacity exhaustion is a capacity fault, not an
indefinite stall.
## 10.4 Output Flow

The PL exposes:
- Displayed order-book state and active-order information as required by the host.
- Best bid, best ask, spread when both sides are non-empty, and selected market-depth values.
- `BOOK_VALID`, processing errors, counters and event-processing status.
- Ordered processing-progress watermarks used by the ARM to track accepted, published and retired book events.

Trade statistics, Match Number ledgers, trade reversals and trade-contribution
reports are not implemented or planned in this project.

The ARM sequence-accounts ITCH `P`, `B` and `Q` messages and skips them without generating normalized FPGA events. The PL receives only the six book operations.

The initial status path is the AXI4-Lite coherent snapshot/status bank. A bulk S2MM status-export path is optional future scope and is not a dependency of event retirement.

# 11. Clock and Reset Architecture

## 11.1 Clock Domains

The final design must identify each clock domain, its source, frequency, and the AXI or custom logic that uses it. Clock frequencies used in tutorials or examples must not be copied into the final XDC or architecture as if they were already selected.

## 11.2 Clock-Domain Crossing

If the producer and consumer operate in different clock domains, the crossing must use a suitable CDC structure.

- Synchronize single-bit status or control signals using an appropriate synchronizer.
- Use an asynchronous FIFO or another proven multi-bit transfer protocol for data buses.
- Do not independently synchronize each bit of a multi-bit event word and assume the resulting word is coherent.

The AMD AXI DMA IP supports synchronous and asynchronous clocking configurations, subject to its documented clock relationships. The actual configuration must follow the selected IP customization and clock plan; see [PG021 Clocking](https://docs.amd.com/r/en-US/pg021_axi_dma/Clocking).

## 11.3 Reset Strategy

Reset sequencing must account for the PS, DMA, stream interfaces,
asynchronous FIFOs, the dedicated order-book AXI master and all PL
state.

A graceful reset:
1. Stops new normalized-event acceptance.
2. Allows accepted work to finish where safe.
3. Drains and accounts for outstanding AXI reads/writes and DMA
   activity.
4. Clears `BOOK_VALID`.
5. Clears event tracking, forwarding and transaction state.
6. Reinitializes the order and price-level DDR pools, BRAM bucket tables
   and global metadata.
7. Assert `INIT_DONE` and report readiness only after initialization responses complete.

A fatal state or memory error follows the fail-stop policy: stop
acceptance and publication, clear `BOOK_VALID`, discard unpublished
younger work, drain/account for outstanding AXI transactions, and
rebuild from a trusted replay/snapshot/recovery point.

Do not reset the AXI master and abandon outstanding transactions while
DDR remains active, then reuse their IDs or buffers without resolving
the responses. Reset release must be synchronized in each relevant
clock domain. A reset of the accelerator does not necessarily reset the
Zynq device or DDR3.
# 12. Interrupt Architecture

## 12.1 Interrupt Sources

The proposed accelerator interrupt-source classes are aligned with `arm_fpga_interface.md` §5.7:

- `IRQ_FATAL_FAULT` — fatal PL fault latched.
- `IRQ_INIT_DONE` — initialization completed or failed.
- `IRQ_QUIESCE_DRAIN` — requested quiesce/drain terminal state reached.
- `IRQ_PROGRESS` — coalescible watermark/progress notification.
- `IRQ_REPORT` and `IRQ_REPORT_FAULT` — reserved for an optional future, separately approved report capability; not active in the initial book-only baseline.

AXI DMA MM2S completion/error interrupts belong to the DMA IP and its driver status path, not the accelerator `IRQ_STATUS` register. There is no separate accelerator batch-completion interrupt in the current per-event processing contract. Exact physical IRQ_F2P wiring and GIC IDs remain Vivado/platform decisions.

## 12.2 ARM Interrupt Handling

The Zynq PS interrupt controller routes interrupt requests to the ARM processor. The interrupt service routine should acknowledge the source, capture essential status and notify the main software flow. Lengthy result processing and recovery actions should generally be performed outside the short interrupt handler.

DMA completion and accelerator completion must be tracked as separate conditions where both are required before an output buffer can be consumed.

## 12.3 Priorities

Interrupt priority assignments are not yet finalized. They should reflect the consequences of delaying each event, such as data-integrity errors versus routine transfer completion. The actual GIC configuration will be recorded with the software architecture and implementation.

---

# 13. Error Handling and Recovery

## 13.1 Error Categories

The architecture distinguishes protocol/feed errors from FPGA book-state errors.

**ARM/feed-side errors:**
- UDP receive loss or transport error.
- Malformed MoldUDP64 packet, message count or message block.
- Unexpected session, missing/duplicate/out-of-order feed sequence.
- Invalid ITCH length, unsupported/unknown message type or invalid field encoding.
- Unknown/stale Stock Locate mapping.
- Re-request, bounded recovery-buffer or snapshot-recovery failure.

**PL/order-book errors:**
- `ADD` using an active Order Reference Number.
- `CANCEL`, `DELETE`, `EXECUTE`, `EXECUTE_WITH_PRICE` or `REPLACE` referencing an unknown order where the operation requires an existing order.
- Cancellation/execution quantity exceeding the remaining quantity.
- Invalid normalized event code, invalid field combination or non-zero reserved bits.
- FIFO overflow, stream framing error, processing timeout or internal state inconsistency.
- DMA/DDR error, or an optional future status-export error if that capability is separately approved, that can cause data loss or make progress uncertain.

Known, correctly framed messages that are explicitly in the protocol skip list consume normal feed sequence positions but do not become FPGA book events. Unknown ITCH types are not silently skipped: the ARM stops forwarding later selected-instrument events and applies the protocol's conservative feed/book-validity policy.

## 13.2 Order-Book Validity

The architecture maintains three distinct validity indicators:

- `FEED_VALID` — ARM-owned; the current feed/session sequence is contiguous and correctly identified.
- `TEST_SOURCE_VALID` — ARM-owned; the functional-test input file and its integrity metadata passed validation.
- `BOOK_VALID` — PL-owned; the displayed book is a trustworthy reconstruction at the latest retired selected-instrument event.

The PL must not assert `BOOK_VALID` merely because a DMA transfer or AXI4-Stream handshake completed. Initialization completion also does not mean the book is current; validity requires a trusted initial state or a defined rebuild/replay process and contiguous application of subsequent selected-instrument events.

The ARM must not write the PL-owned `BOOK_VALID` state as though it
were the owner. The detailed clear/restore handshake and status
register semantics belong in the interface specification.
## 13.3 Coordinated DMA and Accelerator Recovery

The initial PL order-book policy is fail-stop; it does not attempt
rollback after a fatal state or memory error.

A fatal recovery sequence shall:

1. Stop accepting new events by deasserting `TREADY`.
2. Stop publishing further event updates.
3. Clear `BOOK_VALID` and record the failing event tag/feed sequence.
4. Discard younger unpublished event work.
5. Drain/account for outstanding record-master AXI transactions and
   coordinate active DMA transfers using the documented DMA procedure.
6. Preserve transaction/descriptor ownership until completion or
   documented reset termination is established.
7. Reinitialize event/forwarding state, record pools, bucket tables and
   global metadata.
8. Reconstruct from a trusted feed recovery point.
9. Resume event acceptance only after buffer ownership, DMA state and
   PL state are consistent.

The protocol/feed recovery coordinator remains ARM-side. The exact
timeouts and DMA reset controls must be verified with the selected IP
configuration.
# 14. Performance Architecture and Measurement

## 14.1 Provisional Performance Targets

The current targets are taken from `system_requirements.md` v0.11. They are **goals for evaluation, not achieved results or guaranteed capabilities**.

| Parameter | Initial target | Stretch target |
|---|---:|---:|
| Sustained event throughput | 1 million events/s | 10 million events/s |
| Simultaneously outstanding orders | 1,024 | 4,096 |
| PL clock frequency | 100 MHz | 200 MHz, subject to timing closure |
| Processing latency | Measure and characterize | Optimize and characterize; no numerical guarantee yet |

Capacity means simultaneously active orders, not the total number of events processed over time. Throughput measurement must state the event mix, book occupancy, clock frequency, buffer/transfer conditions and measurement boundary.

At 100 MHz, the idealized pipeline initiation interval corresponding to 1 million events/s is 100 cycles/event; 10 million events/s corresponds to 10 cycles/event, assuming no stalls and measuring at the same boundary. At 200 MHz, 10 million events/s corresponds to 20 cycles/event. These are rate conversions, not proposed microarchitectural II requirements: DMA, buffering, PS activity, memory and the exact throughput measurement boundary must also be considered.

## 14.2 Performance Metrics

The design will be evaluated using the following metrics:

| Metric | Meaning |
|---|---|
| Input throughput | Rate at which normalized events arrive |
| Processing throughput | Rate at which the accelerator completes events |
| Output throughput | Rate at which results are transferred or consumed |
| Event latency | Time from the defined input acceptance point to the defined completion point |
| Initiation interval | Clock cycles between accepting consecutive events |
| Clock frequency | Configured and timing-closed operating frequency |
| WNS / TNS | Setup timing slack indicators from implementation timing analysis |
| LUT / FF utilization | Logic and register resource use |
| BRAM utilization | Embedded memory use |
| DSP utilization | DSP slice use |
| DDR transaction behaviour | Access count, size, efficiency and observed bandwidth |
| FIFO occupancy / overflow | Buffer behaviour under realistic and burst traffic |
| CPU utilization | ARM work required to control and feed the accelerator |

For accelerator processing latency, use the SRD's initial boundary: from event acceptance at the defined hardware ingress interface until the corresponding order-book update is committed and its completion status is available internally. Measure PS/PL transfer and full end-to-end latency separately. DMA setup time, queueing, DDR access, accelerator pipeline time and output transfer may contribute to end-to-end latency.

### 14.2.1 Normalized-event data-rate implications

The protocol defines 59 valid serialized bytes per normalized event. At the SRD rates, the valid normalized payload rate is therefore approximately:

| Event rate | 59-byte canonical payload | 64-byte candidate DMA slot |
|---:|---:|---:|
| 1 million events/s | 59 MB/s | 64 MB/s |
| 10 million events/s | 590 MB/s | 640 MB/s |

The 64-byte column is a proposed aligned DMA staging slot, not a change to the 59-byte canonical event image. It includes five zero bytes used only to make each record a convenient 64-byte slot.

At 256 bits, each event occupies two stream beats. At 100 MHz, the idealized stream can provide up to 100 million beats/s; two beats per event imply a theoretical framing ceiling of 50 million events/s before stalls and other limits. The 10-million-events/s stretch target therefore consumes 20 million 256-bit stream beats/s, but this stream calculation does not prove that DDR3, the width converter, DMA, event processing or AXI4-Lite status observation can sustain the target.

The normalized-event DMA bandwidth must be measured separately from raw Ethernet feed bandwidth. Raw network ingress must be calculated from actual MoldUDP64 packet sizes, ITCH message mix and Ethernet/IP/UDP overhead; the 59-byte normalized event is not the raw on-wire ITCH message.

## 14.3 Throughput and Initiation Interval

For a pipeline that can accept one event every clock cycle, the theoretical peak acceptance rate is the clock frequency. If the initiation interval is greater than one cycle, the idealized rate is reduced accordingly:

$$
\text{Ideal throughput} = \frac{f_{clk}}{II}
$$

This is an upper-bound calculation for the pipeline under the stated assumptions. Actual sustained throughput may be lower because of stalls, event dependencies, FIFO backpressure, memory access delays, DMA behaviour and output constraints.

## 14.4 Bottleneck Analysis

The complete system is limited by its slowest sustained stage. Potential bottlenecks include:

- Event reception and normalization in the PS.
- DMA transfer setup and transfer efficiency.
- DDR3 bandwidth and access latency.
- Order lookup and shared-memory conflicts.
- Order-book update dependencies.
- Pipeline initiation interval and timing closure.
- Output transfer and software consumption.

Optimization should follow measurement. Increasing the accelerator clock does not solve a DDR bottleneck, and increasing FIFO depth does not solve a permanent input/processing rate mismatch.

## 14.5 Optimization Sequence

The current optimization sequence is:

1. Verify the sequential functional baseline against the Python reference model.
2. Measure the baseline throughput, latency, resource use and memory behaviour.
3. Inspect critical paths and improve timing through logic restructuring or pipelining where appropriate.
4. Improve memory access patterns and DMA transfer efficiency where measurements show a bottleneck.
5. Evaluate BRAM lookup structures or caching if external-memory access is limiting performance.
6. Introduce parallel processing only where event dependencies and shared-resource conflicts can be handled correctly.
7. Re-run functional verification and performance measurements after each significant change.

The throughput and clock values above are provisional requirements from the SRD, not achieved results. No latency target or measured performance result is claimed in this draft. Actual throughput, timing closure and latency must be established by implementation and repeatable measurement.

---

# 15. Open Decisions and Verification Items

The major order-book structures, memory placement and event-ordering
architecture are selected. The remaining items are implementation,
integration or measurement work.

| Item | Current status | Required next action |
|---|---|---|
| Initial feed | TotalView-ITCH 5.0 / MoldUDP64 selected in `market_data_protocol.md` v1.3 | Confirm provider multicast/re-request/snapshot configuration |
| Normalized logical event | 465-bit payload and six supported book-operation codes defined | Implement shared ARM/SystemVerilog definitions |
| Canonical serialization | 59-byte MSB-first image; two 256-bit beats per event | Verify shared golden vectors, lane mapping, `TKEEP`, `TLAST` and padding |
| DMA batch framing | 64-byte staging slot plus PL event-framing adapter is a candidate | Verify MM2S framing and batch boundaries in actual DMA configuration |
| DMA/HP topology | 256-bit DMA stream and candidate width conversion to HP; record master 64-bit | Choose HP port(s), interconnect and width-converter topology in Vivado |
| Record memory map | Two 32-KiB DDR pools, 32-byte stride | Assign physical base addresses and AXI address width |
| Bucket BRAM implementation | Two 2,048 × 11-bit logical tables | Choose BRAM primitive/banking/port layout and verify inference |
| Event progress/status interface | Accepted/published/retired watermarks defined conceptually | Freeze AXI4-Lite register and coherent-snapshot semantics; bulk S2MM status export is optional future scope |
| Forwarding resources | Four 16-entry buffers selected provisionally | Verify buffer sizing, resource reservation and entry-release logic |
| Lookup concurrency | One outstanding lookup per order/price lookup engine | Measure bottleneck before adding lookup contexts |
| AXI concurrency | Up to four outstanding reads and writes | Implement ID tracking, same-record ordering and response handling |
| Global metadata versioning | Event-tagged pending metadata or equivalent ordered journal required | Specify and verify allocator/list/counter dependencies |
| Clock plan | Not frozen | Define clock sources/frequencies and CDC/reset constraints |
| Snapshot loader | Dedicated loading path required by protocol recovery design | Confirm provider service and define entry/checksum/cutover format |
| Performance | 1M initial / 10M stretch and 100/200 MHz remain goals | Measure throughput, II, latency, DDR traffic, occupancy and resources |
| Timing closure | Not measured | Capture implementation timing and verify all constraints |
# 16. Data-Flow, Operational Modes and Monitoring Integration

## 16.1 Data-Flow Document Boundary

`data_flow.md` v0.7 is the authoritative end-to-end data-flow and
operational-lifecycle document. It defines the system-level movement of
data across the PC, ARM, DDR3, DMA and FPGA processing pipeline, including
the AXI4-Lite status-observation path. It also defines startup, normal processing, backpressure, error
recovery, reset, shutdown, test/live mode transitions and monitoring
responsibilities.

This document remains authoritative for the board and hardware
architecture: PS/PL partition, AXI topology, DMA and memory interfaces,
clocking, reset wiring, memory placement and hardware implementation
constraints. The detailed order-book structures remain owned by
`order_book_design.md`.

## 16.2 Selected Development and Live Input Paths

The selected functional-test path is:

```text
Ubuntu PC / Python test harness
        | Ethernet TCP
        v
ARM test application
        | validate file and integrity
        v
DDR3 test-data buffer
        | AXI DMA MM2S
        v
PL event framing adapter
        | per-event 256-bit AXI4-Stream frames
        v
Order-book processing engine
```

The selected live-feed path is:

```text
Ethernet UDP multicast
        v
ARM MoldUDP64 sequencing and ITCH parsing
        v
Selected-instrument filtering and normalization
        v
DDR3 input staging / AXI DMA MM2S
        v
PL event framing and order-book engine
```

The input modes are mutually exclusive within one stream epoch. The ARM
owns `ACTIVE_MODE`, test-source validity and feed continuity. The PL
owns displayed-book validity and its processing watermarks.

## 16.3 Monitoring Contract

The status/monitoring design shall distinguish:

- `LAST_ACCEPTED`: complete event accepted at FPGA ingress.
- `LAST_PUBLISHED`: latest contiguous logical update visible to eligible younger events.
- `LAST_RETIRED`: latest contiguous event whose required memory writes and internal completion conditions have succeeded.
- DMA transfer completion from FPGA event completion.
- `FEED_VALID`, `TEST_SOURCE_VALID` and `BOOK_VALID` as the applicable validity domains.

The monitoring subsystem should expose operational mode/readiness,
errors, event counters, resource occupancy/high-water marks, backpressure
and transaction activity. The ARM needs a coherent status-snapshot
mechanism for related multiword values. The proposed register map, widths, snapshot handshake and interrupt-source classes are defined in `arm_fpga_interface.md` v0.5. Absolute PS address segments and GIC interrupt IDs remain open until Vivado/RTL integration. A bulk S2MM status-export record format and acknowledgement details would be defined only if that optional future capability is separately approved.

## 16.4 Reset and Mode-Transition Constraints

Resetting the accelerator, DMA or ARM software does not imply that all
other components or DDR state are reset. Reset scope and reset release
must be explicit for each clock domain. A reset or source transition
must prevent stale events, descriptors and any optional future
status-export records from a previous stream epoch from being associated
with a new epoch.

Graceful reset should stop new submissions and drain accepted work and
outstanding transactions where safe. Emergency reset should stop
acceptance/publication and reconstruct the book whenever its state is
uncertain. Full shutdown leaves the book unavailable unless a verified
checkpoint mechanism is later specified.

## 16.5 Data-Flow Implementation Dependencies

The following hardware/interface items remain open:

- Absolute AXI4-Lite address segment, exact RTL register implementation and clock/reset wiring (proposed register offsets and snapshot semantics are in `arm_fpga_interface.md` v0.5).
- Verification of watermark snapshot atomicity and event-tag/session rollover in RTL; the proposed software ABI is specified in `arm_fpga_interface.md` v0.5.
- Optional future S2MM status-export framing, queueing, overflow and acknowledgement, only if separately approved.
- DMA/record-master interconnect and width conversion to the selected
  HP interface.
- Reset sequencing and outstanding transaction termination.
- CDC details and clock frequencies in the implemented Vivado design.
- Snapshot-loader hardware interface and integrity-check implementation.

These items are summarized and tracked in `data_flow.md` v0.7 and the
system document open-item tables.

---

# References

Hardware and board-level verification criteria are coordinated by `../verification/verification_plan.md` v0.21.

1. Project `system_requirements.md`, version 0.10 — single-instrument scope, initial/stretched order capacity, performance targets and verification requirements.
2. Project `market_data_protocol.md`, version 1.2 — Nasdaq TotalView-ITCH 5.0/MoldUDP64 selection, normalized event fields, 256-bit AXI4-Stream serialization, event ordering and ordered progress and snapshot/status requirements.
3. Project `software_architecture.md`, version 0.5 — ARM-side responsibilities, execution proposal, feed processing, DMA/buffer ownership and recovery coordination.
4. Project `order_book_design.md`, version 0.6 — order/price-level record layouts, lookup structures, FIFO/sorted lists, forwarding, event tracking and error handling.
5. AMD, [AXI DMA Product Guide PG021 — Feature Summary](https://docs.amd.com/r/en-US/pg021_axi_dma/Feature-Summary) — supported AXI4 memory-map and AXI4-Stream widths, including 256-bit configurations.
6. AMD, [AXI DMA Product Guide PG021 — User Parameters](https://docs.amd.com/r/en-US/pg021_axi_dma/User-Parameters) — independent memory-map and AXI4-Stream width configuration parameters.
7. AMD, [AXI DMA Product Guide PG021 — Field Descriptions](https://docs.amd.com/r/en-US/pg021_axi_dma/Field-Descriptions) — width compatibility constraints between the memory-mapped and streaming interfaces.
8. AMD, [Zynq-7000 SoC Technical Reference Manual UG585 — AXI_HP Interfaces](https://docs.amd.com/r/en-US/ug585-zynq-7000-SoC-TRM/AXI_HP-Interfaces) — four PS HP slave interfaces connecting PL masters to the PS memory system.
9. AMD, [Zynq-7000 SoC Technical Reference Manual UG585 — Features](https://docs.amd.com/r/en-US/ug585-zynq-7000-SoC-TRM/Features) — PS–PL HP interface capabilities and data widths.
10. AMD, [UG1165 — Integrating AXI CDMA with the Zynq PS HP Slave Port](https://docs.amd.com/r/en-US/ug1165-zynq-embedded-design-tutorial/Integrating-AXI-CDMA-with-the-Zynq-SoC-PS-HP-Slave-Port) — example PS/PL memory-master integration through an HP port.
11. AMD, [AXI DMA Product Guide PG021 — MM2S operation](https://docs.amd.com/r/en-US/pg021_axi_dma/MM2S) — transfer framing and `TLAST` at the programmed transfer boundary.
12. AMD, [AXI Interconnect Product Guide PG059 — AXI Data Width Converter](https://docs.amd.com/r/en-US/axi_interconnect/AXI-Data-Width-Converter) — supported memory-mapped width conversion.
13. Digilent, [Arty Z7 Zynq-7000 SoC Development Board](https://digilent.com/shop/arty-z7-zynq-7000-soc-development-board/) — board variants, device, processor, DDR3, QSPI and supported peripheral capabilities.
14. AMD, [Zynq-7000 SoC Data Sheet: Overview (DS190)](https://www.amd.com/content/dam/xilinx/support/documents/data_sheets/ds190-Zynq-7000-Overview.pdf) — device-level logic, LUT, flip-flop, BRAM and DSP resources.
15. AMD, [Zynq-7000 SoC Technical Reference Manual (UG585)](https://docs.amd.com/r/en-US/ug585-zynq-7000-SoC-TRM) — PS architecture, memory system, PS-PL interfaces, interconnect and clocking.
16. AMD, [AXI DMA LogiCORE IP Product Guide (PG021) — Core Overview](https://docs.amd.com/r/en-US/pg021_axi_dma/Core-Overview) — AXI DMA architecture, MM2S/S2MM paths, AXI4-Lite control and optional scatter-gather operation.
17. AMD, [AXI DMA Clocking (PG021)](https://docs.amd.com/r/en-US/pg021_axi_dma/Clocking) — synchronous and asynchronous clocking configurations for the AXI DMA IP.

---

**Document note:** This is the architecture-aligned working draft for `system_requirements.md` v0.11, `market_data_protocol.md` v1.3, `data_flow.md` v0.7, `software_architecture.md` v0.6 and `order_book_design.md` v0.7. The SRD is the source of truth for project scope, initial/stretched capacities and provisional performance goals. The protocol specification is the source of truth for normalized event semantics and serialization. The order-book design is the source of truth for internal records, data structures and event-state behaviour. The data-flow document is the source of truth for end-to-end lifecycle and operating-mode transitions. Update status labels, block diagrams, memory map, interface widths, clock plan and performance figures as the Vivado design and verification results become available. Update dependent documents when a shared contract or assumption changes.
