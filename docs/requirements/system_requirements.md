# System Requirements Document (SRD)

**Project:** FPGA-Accelerated Real-Time Financial Market Data Processing
Engine\
**Document:** `system_requirements.md`\
**Version:** 0.11\
**Status:** Architecture-Aligned Requirements Baseline — implementation and hardware verification pending\
**Target Hardware:** Digilent Arty Z7-20 (Xilinx Zynq-7020)\
**RTL Language:** SystemVerilog

------------------------------------------------------------------------

## Document Control

| Item | Description |
| --- | --- |
| Project type | FPGA-based market-data processing prototype |
| Primary target | Arty Z7-20 / Zynq-7020 |
| Processing partition | FPGA Programmable Logic (PL) with ARM Cortex-A9 Processing System (PS) |
| Initial instrument count | One |
| Initial order capacity | 1,024 outstanding orders |
| Initial price-level capacity | 1,024 active price levels |
| Requirements status | Architecture baseline established; M0.1 and M0.2 accepted at the host-side level; M0.3.1–M0.3.5 implemented at the Python level; M0.3.5 review, M0.3.6 final acceptance, M0.5 acceptance and hardware implementation remain pending |
| Protocol baseline | `market_data_protocol.md` v1.3 |
| Hardware architecture baseline | `hardware_architecture.md` v0.10 |
| Data-flow baseline | `data_flow.md` v0.7 |
| Software architecture baseline | `software_architecture.md` v0.6 |
| Order-book design baseline | `order_book_design.md` v0.7 |
| ARM–FPGA interface baseline | `arm_fpga_interface.md` v0.5 (proposed ABI; implementation pending) |
| Verification plan baseline | `../verification/verification_plan.md` v0.21 (latest host-side results recorded in the M0 dashboard; hardware verification pending) |

### Revision History

| Version | Description |
| --- | --- |
| 0.11 | Clarified in-flight FREE/RESERVED/ACTIVE pool conservation, preserved quiescent conservation, and documented the still-open SPREAD register encoding under IF-16. |
| 0.10 | Synchronized the verification-plan baseline to v0.17 and recorded M0.2 host-side acceptance; no functional system requirements or interface widths changed. |
| 0.9 | Reconciled deterministic pre-mutation semantic rejection with fail-stop capacity/internal/memory faults; clarified simulator status, SRM milestone namespace and current-baseline versus future-extension scope. |
| 0.8 | Narrowed the normalized-event scope to the six displayed-book operations (`market_data_protocol.md` v1.1) and removed trade-statistics, Match Number ledger and trade-reversal requirements from project scope. |
| 0.7 | Added `verification_plan.md` v0.3 as the system verification authority; aligned functional, protocol, interface, software, recovery and performance requirements with explicit test suites, evidence and milestone acceptance criteria. |
| 0.6 | Added the proposed ARM–FPGA register/snapshot/DMA-buffer interface baseline reference; system requirements remain authoritative for externally visible behaviour. |
| 0.5 | Added explicit ARM software requirements and ownership boundaries; aligned the requirements baseline with software architecture v0.1, protocol v0.8, hardware architecture v0.5 and data-flow design v0.2; added authoritative software-platform and network-stack open decisions |
| 0.4 | Added the Ethernet-TCP functional test-vector path, explicit test/live operating modes, coordinated reset/shutdown requirements, stream-epoch protection, and expanded monitoring/status requirements; aligned document references with protocol v0.7, hardware architecture v0.4, order-book design v0.2 and data-flow design v0.1 |
| 0.3 | Aligned requirements with ITCH 5.0/MoldUDP64 protocol v0.6 and selected order-book architecture: six book operations, separate price levels, backpressure, validity, and staged verification |
| 0.2 | Clarified project boundaries, event semantics, analytics, data integrity, recovery, host interface, observability, and verification requirements |
| 0.1 | Initial engineering requirements |

**Current maintenance alignment (15 December 2026; version 0.11):** Adds explicit in-flight RESERVED pool-conservation equations and records the unresolved SPREAD register encoding as IF-16. Earlier maintenance entries and revision references are historical.

**Historical maintenance note (13 December 2026; SRD version 0.9 at that time):** Reconciled the six-operation contract, pre-mutation rejection versus fail-stop validity policy, development-environment selection status and cross-document references. Historical version references in earlier revision entries are intentionally retained.

## Embedded diagram

The verification levels and evidence flow are defined in [Verification Plan](../verification/verification_plan.md) v0.21. The root-level [verification strategy diagram](../../diagrams/16_verification_strategy.svg) summarizes the staged test approach.

![System context and operating modes](../../diagrams/01_system_context.svg)

The diagram summarizes the two mutually exclusive input modes and the ARM/PL boundary. Requirement statements in this document remain authoritative.

---

# 1. Project Overview

## 1.1 Problem Statement

Financial markets generate continuous streams of market-data messages
describing changes to the state of financial instruments. Depending on
the selected feed protocol, these messages may represent new orders,
order cancellations, order modifications, executions, trades, or other
market events.

A market-data consumer must process the incoming messages in the correct
order and reconstruct the current market state. For an order-level feed,
this includes maintaining the outstanding buy and sell orders that form
an order book.

The reconstructed order book can be used to calculate displayed-book
information such as the best bid, best ask, bid-ask spread, market depth
and order-book imbalance. Trade volume and VWAP are outside this project.

This project aims to develop an FPGA-based hardware accelerator that
consumes an ordered stream of market-data events, maintains an
order-level book for one instrument, and calculates selected market
analytics. The design will be integrated with the ARM processor on the
target Zynq device.

The project is an engineering prototype. It is not intended to implement
a complete exchange or a production trading platform.

## 1.2 Motivation for FPGA Acceleration

General-purpose processors can process market data using software,
multicore execution, SIMD instructions, and optimized data structures.
FPGAs provide a different architectural approach: the processing
pipeline and data paths can be implemented as specialized hardware.

The project will investigate the following potential advantages:

1.  **Pipelining:** Multiple processing stages may operate concurrently
    on different events.
2.  **Hardware parallelism:** Independent calculations and status
    operations may be performed concurrently where dependencies permit.
3.  **Controlled architecture:** The designer can define the processing
    stages, buffering, interfaces, and timing behaviour.
4.  **Specialized data paths:** Hardware can be tailored to the event
    format and selected analytics.
5.  **Predictable processing:** A carefully designed pipeline can
    provide bounded and measurable processing behaviour.

FPGA acceleration is a hypothesis to be evaluated, not an assumed
performance result. The project will measure throughput, latency,
resource utilization, and end-to-end transfer overhead, and compare the
hardware implementation with a software reference implementation.

------------------------------------------------------------------------

# 2. System Scope

## 2.1 Primary Objective

Develop an FPGA-accelerated market-data consumer that reconstructs the
displayed order book for one selected financial instrument from an
ordered stream of normalized market-data events.

The system shall:

1. Accept normalized events produced by an ARM Processing System (PS)
   or a protocol-conformant test harness.
2. Maintain individual displayed orders on separate BUY and SELL sides.
3. Maintain price levels with aggregate quantities and feed-defined
   time ordering within each price level.
4. Calculate best bid, best ask, spread and selected depth values.
5. Reject unsupported normalized event codes and ensure non-book source
   messages cannot mutate the displayed order book.
6. Expose status, validity, errors and performance counters to the ARM.
7. Support simulation, reference-model comparison and deployment on the
   Digilent Arty Z7-20.

The FPGA is a market-data consumer. It does not accept customer orders,
match incoming customer orders or execute trades.
## 2.2 Initial Scope

The initial system supports:

- One selected financial instrument and one logical displayed book.
- Individual-order-level storage with separate BUY and SELL sides.
- 64-bit ITCH Order Reference Numbers.
- Price ordering across active price levels.
- Doubly linked FIFO ordering of orders within each price level.
- Initial capacity of 1,024 simultaneously active orders.
- Initial capacity of 1,024 simultaneously active price levels.
- A normalized event contract defined by
  `market_data_protocol.md` v1.3: six supported book event types, a 465-bit
  logical payload and a 59-byte canonical serialized image.
- Six initial displayed-book operations: `ADD`, `CANCEL`, `DELETE`,
  `EXECUTE`, `EXECUTE_WITH_PRICE` and `REPLACE`.
- ARM/PL control through AXI4-Lite and normalized-event transport through
  the protocol-defined 256-bit AXI4-Stream interface.
- DDR3 storage for fixed-size order and price-level record pools;
  BRAM storage for hash bucket tables and stream/local buffers.
- A correctness-first implementation followed by pipelining, forwarding
  and concurrent DDR transactions.

The ARM owns network reception, MoldUDP64 sequencing, ITCH parsing,
instrument filtering and normalized book-event construction. Non-book
message types are sequence-accounted but are not converted to FPGA events.
The FPGA owns displayed-book reconstruction and the book-validity state.

The development functional-test path uses Ethernet TCP from the Ubuntu
PC to the ARM test application. The ARM validates the test-vector file,
places normalized events in DDR3 and submits them to the FPGA through the
same normalized-event interface used by the later live-feed path. Live
market-data integration uses UDP multicast with MoldUDP64 sequencing and
ITCH parsing on the ARM. These are separate source modes and must not be
mixed within one processing epoch.

The initial 1,024-record pools are fixed design capacities for the first
implementation. The 4,096-order stretch target requires a capacity and
resource review; it is not enabled merely by changing one register.
## 2.3 Out of Scope

The initial implementation will not:

-   Operate as an actual financial exchange.
-   Accept customer orders and execute trades between buyers and
    sellers.
-   Implement an exchange matching engine.
-   Perform automated or algorithmic trading.
-   Connect directly to a live production exchange feed.
-   Claim production-level reliability, throughput, or latency.
-   Support multiple instruments or multiple independent feeds in the
    initial release.
-   Normalize or process ITCH `P` Trade / `B` Broken Trade as FPGA events.
-   Implement any trade-statistics, VWAP, Match Number ledger, trade-reversal
    or trade-contribution processing. These are outside this project.

**Terminology boundary:** The order-book engine reconstructs market
state from market-data events. It does not match incoming customer
orders or decide which orders should trade. Matching-engine
functionality is outside this project's scope.

## 2.4 Assumptions and Constraints

1.  The initial event source is a software-generated feed or testbench.
2.  Events are intended to be applied in feed order.
3.  The selected feed's sequence-number and recovery semantics must be
    understood before claiming correct operation with that feed.
4.  The initial implementation uses one instrument and one order book.
5.  The target is the Digilent Arty Z7-20 board with a Zynq-7020 device.
6.  Performance targets are provisional until the data structures,
    memory architecture, and interface have been evaluated.

------------------------------------------------------------------------

# 3. System Inputs and Event Model

## 3.1 Normalized Event Types

The normalized FPGA interface supports exactly six displayed-book operations:

| Code | Event | Source | Displayed-book effect |
|---:|---|---|---|
| `0x01` | `ADD` | ITCH `A` / `F` | Create an order |
| `0x02` | `EXECUTE` | ITCH `E` | Reduce resting-order quantity |
| `0x03` | `EXECUTE_WITH_PRICE` | ITCH `C` | Reduce resting-order quantity |
| `0x04` | `CANCEL` | ITCH `X` | Reduce remaining quantity |
| `0x05` | `DELETE` | ITCH `D` | Remove the full remaining quantity |
| `0x06` | `REPLACE` | ITCH `U` | Replace the old order reference with a new reference |

`TRADE` (`0x07`) and `TRADE_REVERSAL` (`0x08`) are not supported normalized
book events in this project. ITCH `P` and `B` messages remain part of the
external feed's message stream: the ARM must account for their sequence
positions and handle framing/length validation, but must not generate a
normalized FPGA event for them. The same rule applies to other recognized
source messages that do not change this displayed book.

`MODIFY` is not a normalized event. ITCH `U` is represented as `REPLACE`.

## 3.2 Normalized Event Fields

The logical payload and its field widths are defined by
`market_data_protocol.md` v1.3. The 465-bit logical payload includes
event type, 64-bit old/new order identifiers, side, 32-bit price,
32-bit quantity, three reserved-zero fields (`execution_price`, `match_number`, and
`event_flags`), 64-bit feed sequence, zero-extended 48-bit ITCH timestamp
and 32-bit internal stream-session identifier.

The protocol's normalized `Quantity` field remains **32 bits**. The
FPGA zero-extends it into its **64-bit internal remaining-quantity and
price-level aggregate fields**. This is an internal storage/arithmetic
choice and does not change the 465-bit payload or 59-byte serialization.

The ARM decodes the original ITCH fields and validates each message
before constructing a normalized event. Unused fields are zero, as
required by the protocol field-validity table.

## 3.3 Event Ordering

The ARM forwards selected-instrument events in feed order. The FPGA
may overlap internal lookup and preparation work for multiple events,
but must preserve logical state ordering:

- Event acceptance follows input order.
- Publication of complete logical event updates follows acceptance
  order.
- Retirement follows acceptance order.
- A younger event must not observe a partially published older event.
- A younger event must receive the newest applicable published version
  of a record or bucket entry, or wait for the older dependency.

The FPGA carries the feed sequence number as source metadata. It must
not treat a numerical gap between selected-instrument feed sequence
values as a feed gap, because the ARM filters other instruments and
recognized non-book messages after feed-wide sequence processing.

------------------------------------------------------------------------

# 4. System Outputs

The system shall make the following information available to the host
processor.

| Output | Description |
| --- | --- |
| Order-book state | Current active orders on the buy and sell sides |
| Best bid | Highest active buy price |
| Best ask | Lowest active sell price |
| Spread | Best ask minus best bid, when both sides are non-empty |
| Market depth | Aggregated remaining quantity at selected price levels |
| Order imbalance | A defined comparison of bid-side and ask-side quantities |
| Event status | Accepted, rejected, or error status for processed events |
| Feed status | Sequence continuity and order-book validity status |
| Performance counters | Event counts, FIFO status, occupancy, and measured processing statistics |

The exact host-access mechanism and register/data layout will be
specified in the hardware architecture and interface documents.

------------------------------------------------------------------------

# 5. Functional Requirements

The following requirements define the expected system behaviour.
Requirements that depend on feed-specific semantics are subject to
confirmation in the Market Data Protocol Specification.

## 5.1 Event Ingress and Validation

| ID | Requirement |
| --- | --- |
| FR-01 | The system shall accept normalized market-data events through the defined AXI4-Stream ingress. |
| FR-02 | The system shall buffer accepted event frames and apply backpressure when it cannot safely accept more work. |
| FR-03 | The system shall validate event type, required fields, field ranges, reserved bits and frame structure before applying an event. |
| FR-04 | The system shall preserve the ARM-provided selected-instrument event order. |
| FR-05 | The system shall detect duplicate active order identifiers on `ADD`. |
| FR-06 | The system shall detect book-changing events that reference an unknown order when an existing order is required. |
| FR-07 | The system shall detect quantity underflow, invalid side/price encodings and invalid record pointers. |
| FR-08 | The system shall reserve the resources required for an event before mutating displayed-book state. |
| FR-09 | The system shall not silently drop, overwrite or reorder an accepted event. |
## 5.2 Order-Book Management

| ID | Requirement |
| --- | --- |
| FR-10 | The system shall maintain separate BUY and SELL sides. |
| FR-11 | The system shall maintain individual active orders identified by 64-bit order reference numbers. |
| FR-12 | The system shall support `ADD`, `CANCEL`, `DELETE`, `EXECUTE`, `EXECUTE_WITH_PRICE` and `REPLACE` according to `market_data_protocol.md` v1.3. |
| FR-13 | The system shall locate active orders using an order-ID hash table. |
| FR-14 | The system shall maintain a separate price-level lookup structure keyed by side and price. |
| FR-15 | The system shall maintain each price level's aggregate quantity, active-order count and FIFO head/tail. |
| FR-16 | The system shall preserve order time priority using a doubly linked FIFO queue at each price level. |
| FR-17 | The system shall maintain BUY price levels in descending order and SELL price levels in ascending order. |
| FR-18 | The system shall calculate the best bid from the BUY-list head and the best ask from the SELL-list head. |
| FR-19 | The system shall remove an order when its remaining quantity reaches zero. |
| FR-20 | The system shall remove a price level when its final order is removed. |
| FR-21 | The system shall preserve book validity only while all published state transitions satisfy the defined invariants. |

The first implementation uses 1,024 order records and 1,024 price-level
records. Data-structure details and record layouts are defined in
`order_book_design.md`.
## 5.3 Market Analytics

Requirement identifiers FR-26 and FR-27 are intentionally unassigned in the current baseline. The gap is retained to preserve existing requirement references; these IDs are not aliases for removed trade-statistics or trade-reversal scope.

| ID | Requirement |
| --- | --- |
| FR-22 | The system shall calculate the best bid from the BUY-list head when the BUY side is non-empty. |
| FR-23 | The system shall calculate the best ask from the SELL-list head when the SELL side is non-empty. |
| FR-24 | The system shall calculate the bid-ask spread when both sides contain at least one active order. |
| FR-25 | The system shall calculate market depth by aggregating remaining quantity at price levels. |
| FR-28 | The system shall calculate order-book imbalance using a defined set of bid and ask depth levels. |
| FR-29 | The system shall make selected displayed-book analytics available to the host processor. |

The formulas, depth window, reset behaviour, numeric precision and
measurement interval for FR-25 and FR-28 must be finalized in the
analytics/interface implementation. FR-24 defines the displayed-book
spread concept only; its 32-bit register encoding, crossed-book representation
and overflow behaviour remain open under interface decision IF-16 and must
be resolved before software relies on register `0x1DC`. Division-by-zero
behaviour must be specified. Trade statistics and VWAP are outside this project scope.
## 5.4 Host Interface and Control

| ID | Requirement |
| --- | --- |
| FR-30 | The host processor shall be able to read system status and order-book validity. |
| FR-31 | The host processor shall be able to read supported analytics and performance counters. |
| FR-32 | The host processor shall be able to configure supported operating parameters. |
| FR-33 | The system shall provide a defined reset and initialization sequence. |
| FR-34 | The system shall expose error, recovery and feed-discontinuity status to the host processor. |
## 5.5 Event Sequencing and Recovery

| ID | Requirement |
| --- | --- |
| FR-35 | The ARM shall validate feed-wide MoldUDP64 sequence continuity before instrument filtering. |
| FR-36 | The ARM shall detect missing, duplicate and unexpected feed messages according to the selected protocol. |
| FR-37 | The FPGA shall preserve the order of selected-instrument normalized events. |
| FR-38 | The FPGA may overlap internal work for multiple events only while preserving dependency-correct state, in-order publication and in-order retirement. |
| FR-39 | The FPGA shall expose accepted, published and retired progress watermarks. |
| FR-40 | The system shall distinguish feed validity, test-source validity and displayed-book validity. |
| FR-41 | The system shall stop accepting new state-changing work and invalidate the book after a fatal consistency or memory error. |
| FR-42 | The system shall support reinitialization and reconstruction from a trusted replay or feed-supported snapshot/recovery point. |

The ARM owns `FEED_VALID` and `TEST_SOURCE_VALID`. The FPGA owns
`BOOK_VALID`. No trade-statistics validity domain is defined.


The development test mode uses a separate ARM-owned `TEST_SOURCE_VALID`
status. This status indicates that the uploaded test-vector source has
passed its file and integrity checks. It is not a MoldUDP64 feed-validity
indicator and is not part of the normalized event payload. `ACTIVE_MODE`
identifies whether the system is operating in initialization,
functional-test, live-market-data or maintenance mode.

## 5.6 Operating Modes, Reset and Data-Flow Control

| ID | Requirement |
|---|---|
| FR-43 | The system shall support a functional-test mode in which a PC transfers test-vector data to the ARM over Ethernet TCP. |
| FR-44 | The ARM shall validate the test-vector header/version, event count, payload length and integrity value before submitting test events to the FPGA. |
| FR-45 | The later live-feed mode shall receive UDP multicast, process MoldUDP64 sequencing and parse ITCH messages on the ARM before normalized events are submitted to the FPGA. |
| FR-46 | The system shall enable only one normalized-event source mode at a time. Test-vector and live-feed events shall not be mixed in one stream session. |
| FR-47 | A source-mode transition shall stop or quiesce the old source, account for accepted work, establish a new stream epoch and initialize or reconstruct the book before normal processing resumes. |
| FR-48 | The system shall distinguish graceful reset, emergency reset, DMA-channel reset and full platform restart. Resetting one component shall not be assumed to reset all other components or preserve book validity. |
| FR-49 | The system shall expose active mode, readiness, initialization, reset, quiesce and recovery status to the ARM/host. |
| FR-50 | The system shall prevent stale events, DMA descriptors and status snapshots from a prior stream epoch from being accepted as current-session data. |
| FR-51 | The system shall expose current and high-water occupancy for bounded event/forwarding resources and separate stall/resource-exhaustion diagnostics where practical. |
| FR-52 | The system shall report DMA transfer completion separately from event acceptance, publication and retirement. |
| FR-53 | Related multiword status values and progress watermarks shall be readable as a consistent status snapshot or through an equivalent coherent read protocol. |
| FR-54 | A controlled shutdown shall stop new input, drain or safely account for accepted work and outstanding transactions, preserve required diagnostics, and mark an unpersisted book unavailable. |

The detailed end-to-end sequence is defined in `data_flow.md` v0.7.
The proposed register map, status/command semantics, snapshot protocol and MM2S buffer contract are specified in `arm_fpga_interface.md` v0.5. Absolute PS addresses and RTL instantiation remain implementation items; a bulk S2MM status-export ABI is optional future scope.
## 5.7 Software and Host Requirements

| ID | Requirement |
|---|---|
| SWR-01 | The ARM software shall support the functional-test input path from the Ubuntu PC over Ethernet TCP. |
| SWR-02 | The ARM software shall validate the complete test-vector container before asserting `TEST_SOURCE_VALID` or submitting its events. |
| SWR-03 | The ARM software shall construct normalized events conforming exactly to the protocol-defined 465-bit logical payload and canonical 59-byte serialization. |
| SWR-04 | The ARM software shall manage DDR staging-buffer ownership and DMA transfers so that CPU and DMA do not concurrently modify/read the same buffer without an explicit ownership transition. |
| SWR-05 | The ARM software shall distinguish DMA transfer completion from FPGA event acceptance, publication and retirement. |
| SWR-06 | In live-feed mode, the ARM shall validate MoldUDP64 feed-wide sequence continuity before selected-instrument filtering. |
| SWR-07 | The ARM shall stop forwarding later selected-instrument events when feed continuity is uncertain and coordinate re-request, replay or trusted snapshot recovery. |
| SWR-08 | The ARM shall coordinate source-mode transitions, internal stream-session IDs, reset and recovery so stale events or status snapshots cannot be mistaken for data from a new stream epoch. |
| SWR-09 | The ARM shall expose source validity, accelerator status, progress, errors and performance measurements to the host application. |
| SWR-10 | The software shall perform the cache synchronization and memory barriers required by the implemented PS–PL DMA path. |

The initial Phase 1 runtime is proposed to be bare-metal. The live-feed operating system, network-stack package, CPU-core allocation and interrupt/task model remain implementation decisions; they shall not be treated as selected platform facts until evaluated and recorded in `software_architecture.md`.

# 6. Data Integrity Requirements

The following invariants shall hold whenever `BOOK_VALID=1`:

1. Every active order ID is unique and appears exactly once in the
   order-ID hash table.
2. Every active order appears exactly once in one price-level FIFO
   queue and points to a valid active price-level record.
3. Every active order has a remaining quantity greater than zero.
4. Every active price level has at least one active order.
5. Every price level's aggregate quantity equals the sum of the
   remaining quantities of its FIFO orders.
6. Every price level's order count equals the number of orders in its
   FIFO queue.
7. FIFO previous/next links are mutually consistent and preserve time
   priority.
8. The BUY price list is strictly descending; the SELL price list is
   strictly ascending.
9. Every active price level appears exactly once in its price-level
   hash table and exactly once in its sorted side list.
10. The best bid equals the highest active BUY price; the best ask equals
    the lowest active SELL price.
11. During in-flight allocation, free, reserved and active record counts sum to their configured capacities; when no reservation is pending, free plus active counts equal capacity.
12. A record cannot be active and simultaneously belong to its free
    list.
13. Every pointer is range-checked before dereference; pointer value
    1,024 is NULL, not a valid record index.
14. A younger event cannot observe a partially published older event.
15. A rejected event must not intentionally publish a partial logical
    update.
16. The system must not report the book valid after an unrecovered feed
    discontinuity or a fatal state/memory error.

For the initial capacities:

During in-flight reservation, the order-record pool obeys:

\[
N_{\text{free\_orders}} + N_{\text{reserved\_orders}} + N_{\text{active\_orders}} = 1024
\]

The price-level-record pool obeys the corresponding equation:

\[
N_{\text{free\_levels}} + N_{\text{reserved\_levels}} + N_{\text{active\_levels}} = 1024
\]

When no reservation is pending for a pool:

\[
N_{\text{free\_orders}} + N_{\text{active\_orders}} = 1024
\]

The price-level pool follows the corresponding in-flight and quiescent equations stated above.

If one side is empty, its best price is unavailable. The spread is
unavailable unless both best bid and best ask are valid.

Only displayed-book validity is defined for this project. There is no
separate trade-statistics validity domain.
# 7. Error Handling and Fault Management

## 7.1 Invalid Events

Examples include:

- `ADD` with an already active order ID.
- `CANCEL`, `DELETE`, `EXECUTE`, `EXECUTE_WITH_PRICE` or `REPLACE`
  referencing an unknown order where an existing order is required.
- A zero or out-of-range quantity where the protocol disallows it.
- A cancellation or execution quantity larger than the order's
  remaining quantity.
- Invalid event code, side, reserved bits or normalized field
  combination.
- An out-of-range record pointer, broken list link or detected
  aggregate inconsistency.

The FPGA shall validate an event and reserve its required resources
before state mutation. A transient lack of buffer/transaction capacity
causes backpressure; it is not by itself an invalid event.

A deterministic semantic rejection detected during read-only preflight (including duplicate active order ID, unknown referenced order, or an update quantity greater than the known remaining quantity) shall not mutate the book. It is reported as `REJECTED`; the prior snapshot and `BOOK_VALID` remain unchanged in the reference-model contract. The integration controller must separately decide whether the source stream can safely continue; a feed-continuity or parser-integrity failure is handled by clearing ARM-owned `FEED_VALID` and requesting PL book invalidation.

A configured-capacity fault, detected pointer/list/aggregate inconsistency, partial state-mutation failure or AXI memory error means the reconstructed state may no longer be trusted. The FPGA shall:
1. Prevent the event from being published as a valid state transition.
2. Preserve the last safely available state for diagnostics where possible.
3. Capture the event tag, feed sequence and error code.
4. Clear `BOOK_VALID` and stop accepting unsafe work.
5. Drain/account for outstanding transactions and coordinate reconstruction.

The initial implementation does not attempt rollback of partially issued DDR writes. Once a fatal state/memory failure is detected, the book is invalidated, outstanding transactions are drained/accounted for, and the state is rebuilt.
## 7.2 FIFO and Backpressure

The normalized-event ingress shall use AXI4-Stream valid/ready
handshaking as defined in `market_data_protocol.md` v1.3.

The design shall:

- Deassert `TREADY` when the ingress queue, event-tracking queue,
  forwarding resources or downstream processing stages cannot safely
  accept more work.
- Require the producer to hold `TVALID`, `TDATA`, `TKEEP` and `TLAST`
  stable while `TVALID=1` and `TREADY=0`.
- Never silently drop, overwrite or reorder an accepted event.
- Track queue and forwarding-buffer occupancy and stall cycles.
- Distinguish temporary resource pressure from permanent capacity
  exhaustion.
- Report overflow or an upstream source that violates the handshake
  contract as an error.

If an upstream live feed cannot be paused, the ARM must buffer the
selected-instrument events within a bounded queue. If that queue
overflows, feed/book continuity cannot be assumed; the system shall
invalidate the affected state and recover rather than silently losing
events.
## 7.3 Sequence Discontinuity and Recovery

For a feed that uses monotonically increasing sequence numbers, a gap
shall be detected according to the feed's sequence rules.

For example, receiving sequence numbers 100, 101, 102, and then 104
indicates that sequence 103 may be missing, assuming no wraparound or
protocol-specific exception applies.

When a gap is confirmed:

1.  Mark the order book invalid.
2.  Record the expected and observed sequence information where
    practical.
3.  Notify the host processor.
4.  Stop presenting derived book data as valid.
5.  Recover using the procedure defined for the feed, such as
    reinitialization from a snapshot followed by replay of subsequent
    events.

The initial prototype may implement a simplified reset-and-replay
recovery procedure. Full exchange-grade recovery is not an initial
requirement.

## 7.4 Reset and Initialization

The design shall define reset behaviour for the event pipeline, event
tracker, forwarding buffers, AXI transaction trackers, BRAM bucket
tables, DDR record pools, global metadata and status registers.

The FPGA initialization sequence shall:
1. Wait for the PS DDR controller to be ready.
2. Disable event acceptance and keep `BOOK_VALID=0`.
3. Initialize the order-record and price-level record pools.
4. Clear both BRAM hash bucket tables.
5. Construct order and price-level free lists.
6. Initialize sorted-list heads/tails, active counts and validity state.
7. Wait for all initialization DDR write responses.
8. Assert `INIT_DONE`/ready only after successful completion.

A graceful reset stops new acceptance, completes or safely terminates
current work, drains outstanding AXI transactions, clears book validity
and reinitializes the state. A fatal-error recovery stops acceptance,
prevents further publication, discards unpublished younger work, drains
and accounts for outstanding transactions, then rebuilds from a trusted
recovery point.

The FPGA must not abandon outstanding AXI transactions while the DDR
system remains active and then reuse their transaction identifiers or
buffers without resolving them.
# 8. Performance Requirements

All performance targets in this section are provisional engineering
goals. They must be validated against the selected order-book data
structure, FPGA resource capacity, memory access pattern, and
host-interface overhead.

| Parameter | Initial Target | Stretch Target |
| --- | --- | --- |
| Sustained event throughput | 1 million events/s | 10 million events/s |
| Simultaneously active orders | 1,024 | 4,096, subject to capacity redesign |
| Simultaneously active price levels | 1,024 | Re-evaluate for 4,096-order stretch |
| PL clock frequency | 100 MHz | 200 MHz, subject to timing closure |
| Processing latency | Measure and characterize | Optimize and characterize |
| Processing architecture | Correct sequential baseline, then pipelined multi-event processing | Higher concurrency only where verified |


## 8.1 Throughput

Throughput is the number of valid input events processed per second over
a defined measurement interval.

The initial target is 1 million events per second. The stretch target is
10 million events per second.

The benchmark shall state the event mix, order-book occupancy, input
pattern, clock frequency, and whether host-transfer overhead is
included.

## 8.2 Latency

Processing latency shall initially be measured from the acceptance of an
event at the defined hardware ingress interface to the point at which
the corresponding order-book update is committed and its completion
status is available internally.

The measurement boundary must be documented. End-to-end latency
including host software and PS-PL transfers shall be measured separately
where applicable.

Average, maximum observed, and distribution-based latency measurements
should be reported. The project shall not claim a worst-case bound
unless the design and measurement method justify it.

## 8.3 Order Capacity

The initial design shall target at least 1,024 outstanding orders. The
architecture should be evaluated for possible expansion to 4,096 orders.

Capacity refers to simultaneously active orders, not the total number of
events processed over time.

## 8.4 Clock Frequency

The initial target clock is 100 MHz. A 200 MHz stretch target may be
investigated if timing closure and resource utilization permit.

A higher clock frequency does not automatically guarantee higher event
throughput. Memory access dependencies, pipeline stalls, and
event-processing cycles must also be considered.

------------------------------------------------------------------------

# 9. Observability and Diagnostics

The system shall expose sufficient status and counters to support
functional verification, fault diagnosis and performance analysis.

| Diagnostic | Purpose |
|---|---|
| Accepted / published / retired event counts | Distinguish transfer, logical visibility and completion |
| Event counts by type | `ADD`, `EXECUTE`, `EXECUTE_WITH_PRICE`, `CANCEL`, `DELETE`, `REPLACE` |
| Event-tracking queue occupancy | Current and maximum in-flight events |
| Forwarding-buffer occupancy | Current and maximum occupancy for order, price-level and bucket buffers |
| Outstanding AXI reads/writes | Current transaction concurrency |
| DDR read/write error count | Memory fault diagnosis |
| Order/price hash-chain maximum length | Hash distribution and lookup behaviour |
| Price-list traversal maximum | Sorted-list insertion cost |
| Active order/price-level counts | Current book utilization |
| Free order/price-level counts | Remaining record capacity |
| Input backpressure cycles | Time producer is stalled by the FPGA |
| Sequence and invalid-event counters | Feed and state-transition faults |
| `FEED_VALID` / `TEST_SOURCE_VALID` / `BOOK_VALID` | Separate validity domains |
| `INIT_DONE`, `BUSY`, `ERROR` | Initialization and operating state |
| Processing latency / throughput | Measured accelerator behaviour |

The monitoring interface shall also distinguish:

- `LAST_ACCEPTED`, `LAST_PUBLISHED` and `LAST_RETIRED` progress.
- `INIT_DONE`, `SYSTEM_READY`, active operating mode, reset/quiesce and
  recovery state.
- `TEST_SOURCE_VALID` in functional-test mode, separately from live
  `FEED_VALID`.
- MM2S channel completion and errors separately from FPGA event
  processing completion; any future S2MM status-export completion is an
  optional interface, not an initial-baseline dependency.
- Current occupancy, high-water marks and stall cycles for the event
  tracker and four forwarding structures.
- Outstanding DDR reads/writes, successful completions and AXI errors.
- Status-snapshot sequence or equivalent coherent-read indication.

Counter widths, saturation/wrap behaviour, clear semantics, event
tag/session reporting, snapshot handshake and AXI4-Lite register
addresses will be defined in the hardware/interface specification.
# 10. Target Hardware and Development Environment

| Component | Selection |
| --- | --- |
| FPGA board | Digilent Arty Z7-20 |
| FPGA device | Xilinx Zynq-7020 (`XC7Z020-1CLG400C`) |
| RTL language | SystemVerilog |
| Preferred RTL simulation candidate | Verilator (not yet frozen; see VP-02) |
| Preferred waveform viewer candidate | GTKWave (not yet frozen; see VP-02) |
| Synthesis and implementation | Xilinx Vivado |
| Host processor | ARM Cortex-A9 Processing System |
| On-chip memory | BRAM for hash bucket tables, stream buffers and local state |
| Record memory | DDR3 order/price-level pools through a dedicated 64-bit PL AXI master via a PS HP interface |
| Event ingress | Protocol-defined 256-bit AXI4-Stream, two beats per event |
| Control/status | AXI4-Lite |
| Bulk event movement | AXI DMA MM2S proposed for normalized-event batches from DDR3 to PL |

The ARM PS handles feed reception, MoldUDP64 sequencing, ITCH parsing,
selected-instrument filtering, six-operation event normalization and
system control. In the first functional milestone, a
software test harness supplies protocol-conformant normalized events;
live feed reception is a later integration stage.

The FPGA PL validates normalized event frames, maintains the displayed
order book, calculates selected book analytics, manages book validity
and exposes ordered processing progress, errors and coherent book status through the AXI4-Lite snapshot/status interface. The order and
price-level record pools reside in DDR3; the hash bucket tables reside
in BRAM; global book metadata resides in PL registers.

Development begins with simulation and reference-model comparison,
then proceeds to synthesis, implementation and physical-board testing.
# 11. Verification Requirements

The system shall be verified at module and system level before being
considered complete.

## 11.1 Functional Verification

Verification shall include:

1. `ADD` buy and sell orders, including existing and new price levels.
2. Partial and full `CANCEL`.
3. Full `DELETE`.
4. Partial and full `EXECUTE`.
5. `EXECUTE_WITH_PRICE` from either source Printable value; both cases must produce identical displayed-book behaviour because source execution metadata is discarded before normalization.
6. `REPLACE` with same-price and different-price cases, including a
   replacement that creates or removes a price level.
7. Duplicate order IDs and unknown order references.
8. BUY/SELL separation, sorted price lists and best bid/ask.
9. FIFO order preservation at each price level.
10. Price-level aggregate quantity and order-count consistency.
11. Hash collisions, chain insertion/deletion and bucket-head updates.
12. Free-list allocation/release and capacity boundaries.
13. Reference-model comparison after each retired event.
14. Rejection of unsupported normalized codes `0x07`, `0x08` and unknown values without displayed-book mutation.
## 11.2 Interface and Fault Verification

Verification shall include:

1. Canonical 59-byte normalized event serialization and two-beat
   256-bit AXI4-Stream framing.
2. `TVALID`/`TREADY` backpressure and stable payload while stalled.
3. No event drop, overwrite or reordering.
4. Event-tracking queue and each forwarding buffer reaching full
   occupancy and recovering.
5. Read forwarding from pending DDR write versions.
6. Multiple versions of the same record and newest-applicable-version
   selection.
7. Four outstanding read and four outstanding write transactions,
   including delayed and reordered responses where permitted.
8. Same-record read-after-write and write-after-write hazards.
9. Initialization, graceful reset and fatal-error recovery while
   transactions are outstanding.
10. Invalid operation, pointer-range, invariant and capacity errors.
11. Independent `FEED_VALID`, `TEST_SOURCE_VALID` and `BOOK_VALID` transitions.
12. Ordered accepted/published/retired watermarks and coherent AXI4-Lite progress/status snapshot readout.
## 11.3 Performance Verification

The design shall be tested for:

-   Sustained throughput under a documented event mix.
-   Processing latency under representative workloads.
-   Performance at different order-book occupancies.
-   FIFO occupancy under burst traffic.
-   Resource utilization after synthesis and implementation.
-   Timing closure at the target clock frequency.
-   End-to-end performance including PS-PL transfer overhead where
    applicable.

## 11.4 Software Reference Model

A software reference implementation should be developed independently of
the RTL. It will process the same event sequences and provide expected
order-book and analytics results.

The RTL simulation results shall be compared against the reference model
for deterministic test sequences and randomized test sequences.

The reference model must use the same explicitly documented event
semantics as the hardware design.


## 11.5 Verification Plan Traceability

`verification_plan.md` v0.21 is the cross-layer authority for verification levels, stable test IDs, golden-vector usage, assertions, pass/fail evidence and milestone acceptance criteria. This SRD remains authoritative for what the system is required to do; the verification plan defines how those requirements are tested. Requirement changes must be reflected in the traceability table before the related test is considered complete.

------------------------------------------------------------------------

# 12. Potential Industry Relevance

Low-latency market-data processing is relevant to market-data
infrastructure providers, exchanges, trading firms, and financial
institutions.

Organizations operating in this broad industry include LSEG, Nasdaq,
Cboe Global Markets, and CME Group. Their actual systems, protocols,
performance requirements, and architectures are not assumed to be known
or replicated by this project.

The prototype is intended to demonstrate engineering concepts relevant
to high-performance market-data processing. It must not be described as
an implementation of any named organization's internal system.

------------------------------------------------------------------------

# 13. Future Extensions

Potential future extensions include:

-   Multiple financial instruments.
-   Multiple market-data feeds.
-   Multi-feed normalization and sequencing.
-   More advanced order-book data structures.
-   Multiple parallel order-book processing engines.
-   Additional hardware-accelerated analytics.
-   Comparison of CPU-only, FPGA-only, and heterogeneous CPU-FPGA
    implementations.
-   More extensive performance and reliability testing.

Ethernet PC-to-ARM functional-test upload, UDP/MoldUDP64 feed reception, ITCH 5.0 mapping, DDR3 record pools and AXI DMA staging are already part of the current system baseline; they are not future extensions. Provider-specific snapshot/replay cutover remains an open integration dependency, not a claim of completed implementation. The items listed above remain future extensions unless formally added through a requirements revision.

------------------------------------------------------------------------

# 14. Development Milestones

These SRD lifecycle milestones use the `SRM-xx` namespace. They are distinct from the verification-plan `M0.1`–`M0.5` development submilestones.

| Milestone | Description | Expected output |
| --- | --- | --- |
| SRM-01 | Requirements refinement | Approved system requirements |
| SRM-02 | Market-data protocol investigation | Protocol and internal event specification |
| SRM-03 | Hardware architecture design | Block diagram and interface definitions |
| SRM-04 | Order-book data structure design | Data-structure and memory-access design |
| SRM-05 | Software reference model | Executable model and test vectors |
| SRM-06 | RTL implementation | Synthesizable SystemVerilog modules |
| SRM-07 | Functional verification | Self-checking testbenches and comparison results |
| SRM-08 | AXI and PS-PL integration | Host-accessible FPGA subsystem |
| SRM-09 | FPGA deployment | Working implementation on Arty Z7-20 |
| SRM-10 | Performance optimization | Measured throughput, latency, and resource report |

------------------------------------------------------------------------

# 15. Open Decisions and Items to Resolve

The major protocol and architecture choices are recorded in
`market_data_protocol.md` v1.3, `hardware_architecture.md` v0.10,
`software_architecture.md` v0.6, `order_book_design.md` v0.7,
`data_flow.md` v0.7 and `arm_fpga_interface.md` v0.5.
The remaining items are implementation or measurement tasks. Trade-statistics and trade-reversal processing are outside project scope, not roadmap items.

| ID | Open item | Required follow-up |
|---|---|---|
| OD-01 | Exact feed provider/service configuration | Confirm multicast groups, re-request service, entitlement, retention and snapshot/recovery details with the selected provider. |
| OD-02 | DMA batch framing and width topology | Verify event `TLAST` generation, any 64-byte staging adapter, DMA-side width conversion and HP connection in Vivado. |
| OD-03 | Progress/status delivery | Freeze AXI4-Lite snapshot/status semantics and verify coherent watermark/error reads; bulk S2MM status export is optional future scope requiring a separate requirement revision. |
| OD-04 | AXI4-Lite register implementation and physical address segment | Proposed relative offsets/access semantics and validity ownership are in `arm_fpga_interface.md` v0.5; freeze the absolute Vivado segment and verify RTL. |
| OD-05 | Clock and CDC plan | Select actual clock sources/frequencies and verify asynchronous crossings/reset release. |
| OD-06 | Hash distribution and worst-case chain length | Measure selected XOR-fold hash functions over representative and adversarial data. |
| OD-07 | Forwarding/event queue sizing | Validate the provisional 16-entry depths under realistic event mixes and dependency stress. |
| OD-08 | Record allocation and metadata journaling | Verify all event resource requirements, especially `REPLACE` and new/empty price-level transitions. |
| OD-09 | 4,096-order stretch design | Re-evaluate record-pool capacities, pointer encodings, bucket counts and BRAM usage. |
| OD-10 | Snapshot/replay implementation | Confirm provider cutover semantics and design the separate snapshot transfer/checksum interface. |
| OD-11 | Normalized-event contract/schema closeout | Freeze the six-operation profile, reserved-zero fields, versioned schema and field-to-test traceability before RTL interface implementation. |
| OD-12 | Performance | Measure throughput, initiation interval, latency, DDR traffic, buffer occupancy, timing slack and FPGA resources. |
| OD-13 | Status snapshot/register implementation | Proposed coherent snapshot handshake and register widths are in `arm_fpga_interface.md` v0.5; finalize counter policy and verify atomic capture in RTL. |
| OD-14 | Operational-mode interface implementation | Proposed mode codes, active-mode readback and stream-session programming are in `arm_fpga_interface.md` v0.5; verify command acknowledgement and epoch transitions. `TEST_SOURCE_VALID` remains ARM-owned software state. |
| OD-15 | Reset and shutdown sequencing | Verify component reset scopes, DMA termination, transaction drain and safe software restart. |
| OD-16 | Phase 1 bare-metal TCP/IP stack and Ethernet driver | Select and verify the supported BSP/network stack for the PC test-upload path. |
| OD-17 | Live-feed ARM runtime and concurrency model | Compare bare-metal and embedded Linux using receive rate, burst handling, recovery, DMA integration, memory use and measured latency. |
| OD-18 | Test-container format and result-return transport | Define framing, version, integrity algorithm, acknowledgement and host result protocol in `software_architecture.md`. |


The verification methods, test IDs, pass criteria and milestone gates are defined in `../verification/verification_plan.md` v0.21.
