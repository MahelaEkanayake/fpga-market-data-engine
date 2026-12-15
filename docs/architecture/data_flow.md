# Data Flow Design

**Project:** FPGA-Accelerated Real-Time Financial Market Data Processing Engine
**Document:** `data_flow.md`
**Version:** 0.7

**Status:** Initial end-to-end design draft — architecture decisions aligned; interface implementation and verification pending
**Target hardware:** Digilent Arty Z7-20 / Zynq-7020 (`XC7Z020-1CLG400C`)
**RTL language:** SystemVerilog
**Date:** 15 December 2026

**Maintenance note:** Version 0.7 aligns snapshot membership, first-error retention, status flags, interrupt ownership and current cross-document references. Version 0.6 removes obsolete trade-ledger dependencies and corrects status/diagnostic terminology. Version 0.5 aligned normalized-event flow with the six-operation protocol v1.1 profile. No payload-width, serialization or stream-framing change is made.

**Aligned documents:** `system_requirements.md` v0.11; `market_data_protocol.md` v1.3; `hardware_architecture.md` v0.10; `software_architecture.md` v0.6; `order_book_design.md` v0.7; `arm_fpga_interface.md` v0.5

---

## Document Status and Conventions

This document defines the end-to-end movement and lifecycle of information across the PC test environment, ARM Processing System (PS), DDR3, DMA, FPGA Programmable Logic (PL), and host application. It records selected project decisions and provisional implementation details. It does not claim that the software, RTL, Vivado block design or recovery machinery has already been implemented or verified.

The following labels are used:

- **Selected:** an agreed project direction.
- **Provisional:** an initial capacity, parameter or mechanism that still requires measurement or detailed interface design.
- **Open:** an unresolved implementation or external dependency.
- **Implemented:** present in source code or the hardware design.
- **Verified:** demonstrated by a repeatable test with recorded evidence.

The document owns cross-component data flow and operational lifecycle. Board topology and AXI integration are owned by `hardware_architecture.md`; protocol facts and normalized event encoding are owned by `market_data_protocol.md`; internal records and event-state behaviour are owned by `order_book_design.md`.

### Revision history

| Version | Description |
|---|---|
| 0.7 | Aligned snapshot/live-register ownership, first-error retention and operational status flags with the proposed ARM–FPGA ABI; clarified book-only EXECUTE semantics. |
| 0.6 | Removed obsolete ARM ledger/report dependencies; corrected truncated diagnostic text and aligned status delivery with the initial book-only interface. |
| 0.5 | Aligned end-to-end normalized-event flow and validity domains with the six-operation book-only profile (`market_data_protocol.md` v1.1). |
| 0.4 | Added explicit verification-plan authority and cross-links for end-to-end test sequencing, DMA/event accounting, source-mode isolation, backpressure, validity, reset and recovery acceptance tests. |
| 0.3 | Added software-architecture ownership and explicit feed-sequencing boundary; updated embedded diagrams to distinguish TCP test flow, UDP feed recovery, DMA/staging framing, PL admission/backpressure and validity ownership; added the ARM–FPGA interface specification reference and aligned snapshot, DMA ownership and quiesce/drain vocabulary with interface ABI draft v0.1. |
| 0.2 | Added source-mode/session identity, progress watermarks, test-source validity, DDR staging-slot distinction and operational reset/recovery lifecycle. |
| 0.1 | Initial end-to-end data-flow draft covering system domains, startup, normal event processing, backpressure, recovery, reset/shutdown, operating modes and monitoring. |

## Embedded diagrams

The system-level test sequence and acceptance gates are defined in [Verification Plan](../verification/verification_plan.md) v0.21; diagrams 16–18 show the verification hierarchy, environments and traceability.

![End-to-end data flow](../../diagrams/02_data_flow.svg)

![PL event pipeline and commit ordering](../../diagrams/06_event_pipeline.svg)

![Backpressure and resource exhaustion](../../diagrams/07_backpressure.svg)

![Validity ownership and coordinated recovery](../../diagrams/08_validity_recovery.svg)

![Startup and initialization](../../diagrams/09_startup_initialization.svg)

![ARM software components](../../diagrams/10_software_architecture.svg)

![PS–PL interface topology](../../diagrams/12_ps_pl_interface.svg)

![DMA buffer ownership](../../diagrams/13_dma_buffer_ownership.svg)

![Control lifecycle and quiesce/drain](../../diagrams/14_control_lifecycle.svg)

![Coherent status snapshot](../../diagrams/15_status_snapshot.svg)

These are logical design views. Proposed register offsets and command/snapshot semantics are defined in `arm_fpga_interface.md` v0.5. Absolute PS address segments, DMA IP settings, clock/CDC topology, any separately approved future S2MM status-export encoding and timing remain subject to Vivado integration and verification.

---

# 1. Introduction and Scope

## 1.1 Purpose

The purpose of this document is to describe how market-data information moves through the complete FPGA-accelerated processing system, from its source to the reconstructed order book and host-visible results.

It defines:

- Development test-vector flow from the PC to the ARM and FPGA.
- Later live market-data flow from UDP multicast through ARM feed processing.
- ARM-to-FPGA normalized-event transfer.
- FPGA event acceptance, lookup, reservation, update, publication, writeback and retirement.
- Return of ordered progress, book status and diagnostic errors.
- Startup, backpressure, error recovery, reset, shutdown and source-mode transitions.
- Operational monitoring and performance-measurement boundaries.

## 1.2 Scope

The initial data-flow design targets one selected instrument and one logical displayed order book on the Digilent Arty Z7-20 / Zynq-7020.

The system contains:

| Component | Role |
|---|---|
| Ubuntu PC / Python test environment | Generates normalized test vectors, maintains an independent reference model and evaluates results |
| ARM Cortex-A9 PS | Receives test files or live feed data, validates and normalizes events, manages DMA and coordinates recovery |
| DDR3 | Holds MM2S event staging buffers, order and price-level records, and ARM feed-recovery/test buffers; bulk S2MM status-export buffers are optional future scope |
| AXI DMA | Moves normalized-event batches from DDR3 to PL; a progress/status return path is subject to ABI implementation |
| FPGA PL | Validates normalized events, reconstructs the displayed book and produces status/progress information |
| Host application | Configures, monitors, compares and reports system behaviour |

The ARM software module boundaries and runtime choices are defined in `software_architecture.md`; board topology and AXI integration remain in `hardware_architecture.md`. The detailed order-book record structures, hash tables, sorted lists and forwarding implementation are not redefined here.

## 1.3 System Boundary

The project is a market-data consumer. It reconstructs the displayed market state from exchange-published events. It does not accept customer orders, match customer orders, execute trades or provide exchange/brokerage infrastructure.

## 1.4 Operating Configurations

Two input configurations are defined.

### Functional development mode

**Selected PC-to-board transport: Ethernet TCP.** A PC/Python test harness uploads a test-vector file to an ARM application over the board's Ethernet interface. The ARM validates the file, stages normalized events in DDR3 and submits them through the normal DMA/event path.

The test application compares FPGA results against the independent Python reference model.

### Embedded live-feed mode

The ARM receives the selected market-data feed using UDP multicast and MoldUDP64 framing. It performs feed-wide sequence tracking, ITCH parsing, instrument filtering and normalized-event construction. The PL receives only the project-defined normalized event format.

The PC TCP test transfer is a development transport and is not the live market-data protocol. Live feed operation remains UDP multicast / MoldUDP64 / ITCH.

## 1.5 Terminology

| Term | Meaning |
|---|---|
| PS | Zynq Processing System containing ARM Cortex-A9 processors |
| PL | FPGA Programmable Logic |
| Normalized event | Project-defined 465-bit logical representation of a supported market-data message |
| Canonical event image | 59-byte MSB-first serialization of the 465-bit logical payload plus seven zero padding bits |
| Event acceptance | Acceptance of the complete normalized frame by the FPGA input logic |
| Publication | Atomic logical visibility of the event's complete order-book update to eligible younger events |
| Retirement | Completion of required book-state writes and event-specific internal completion conditions in acceptance order |
| Backpressure | Flow control applied when a consumer cannot safely accept more data |
| Stream epoch | A logical processing session identified by the ARM-owned internal stream-session ID |
| `FEED_VALID` | ARM-owned validity of live feed session/sequence continuity |
| `TEST_SOURCE_VALID` | ARM-owned validity of an uploaded functional test source |
| `BOOK_VALID` | FPGA-owned validity of the displayed order book |


---

# 2. System-Level Data Flow

## 2.1 Major Data-Flow Domains

The architecture is divided into five domains:

1. PC/host test-data generation and comparison.
2. ARM-side live feed reception and normalization.
3. ARM-to-FPGA bulk event transfer.
4. FPGA event processing and memory access.
5. FPGA-to-ARM/host progress, diagnostics and coherent book-status delivery.

The event DMA path and the dedicated PL record-memory master are separate logical memory masters. Both access DDR3 and compete for shared DDR-controller bandwidth.

## 2.2 Functional Test-Data Flow

```text
Ubuntu PC / Python test harness
    |  normalized test-vector file
    |  Ethernet TCP
    v
ARM test application
    |  validate header/version/count/length/integrity
    v
DDR3 test-data staging buffer
    |  AXI DMA MM2S
    v
PL event-framing adapter
    |  256-bit AXI4-Stream, two beats per event
    v
FPGA order-book engine
    |  progress/status and book summary
    v
ARM / host result collector
    |  compare against Python reference model
    v
Test report
```

TCP provides a reliable byte-stream transport and permits sender-side flow control during test upload. The ARM must still validate application-level file structure and integrity; TCP delivery alone does not prove that the test-vector file is semantically valid.

## 2.3 Embedded Live-Feed Flow

```text
Market-data source
    | UDP multicast
    v
ARM Ethernet / UDP receive path
    v
MoldUDP64 framing, session and sequence management
    v
ITCH message parsing and validation
    v
Feed-wide sequencing before instrument filtering
    v
Selected-instrument filtering
    v
Normalized event construction
    v
DDR3 input staging
    | AXI DMA MM2S
    v
PL event-framing adapter
    v
FPGA order-book processing
    | coherent status / progress snapshot
    v
ARM progress/status and diagnostics manager
    v
Host application
```

The ARM performs feed-wide sequencing before instrument filtering. Therefore, feed sequence values carried by selected-instrument normalized events may contain gaps caused by messages for other instruments. Such gaps do not, by themselves, indicate missing FPGA input events.

## 2.4 Memory and AXI Data Paths

Three data paths must be distinguished:

| Path | Function | Interface direction |
|---|---|---|
| AXI DMA MM2S | Transfers normalized-event batches from DDR3 to PL | DDR3 → AXI4-Stream → PL |
| Dedicated PL record-memory master | Reads/writes order and price-level records | PL → AXI memory-mapped → PS HP path → DDR3 |
| AXI4-Lite snapshot/status | Provides coherent progress, occupancy, counters and displayed-book summary; live STATUS and sticky first-error registers remain separately readable | PL snapshot bank and live registers → ARM PS |

The record-memory master is a separate master from AXI DMA. The record master uses a 64-bit data path through a PS HP interface. The 256-bit DMA stream path requires an appropriate memory-side width and verified width-conversion/interconnect topology to the HP interface. The final Vivado topology is not yet frozen.

## 2.5 Domain Ownership

| Function | ARM PS | FPGA PL |
|---|---|---|
| PC test-file reception | Owns | — |
| Test-file validation | Owns | — |
| UDP reception | Owns | — |
| MoldUDP64 sequencing/session | Owns | — |
| ITCH parsing | Owns | — |
| Instrument filtering | Owns | — |
| Normalized event construction | Owns | Validates received representation |
| DMA configuration and buffer ownership | Owns/control | Consumes the MM2S event stream; DMA channel status is observed separately |
| Order/price record lookup and updates | — | Owns |
| Event publication and retirement | Observes | Owns |
| PL progress/status | Reads and interprets | Produces ordered book-processing progress and errors |
| `FEED_VALID` | Owns | Does not set |
| `TEST_SOURCE_VALID` | Owns | Does not set |
| `BOOK_VALID` | Observes | Owns |
| Performance and host reporting | Coordinates | Supplies hardware counters/status |

---

# 3. System Initialization and Startup Flow

## 3.1 Startup Phases

Startup is divided into four phases:

1. PS/platform startup.
2. PL accelerator initialization.
3. Input-source configuration.
4. Test-source validation or live-feed synchronization.

The startup order depends on the selected boot mode and bitstream-loading arrangement. The system must not assume one universal BootROM/FSBL/PL sequence for every boot configuration.

## 3.2 Phase A — PS Platform Startup

The Zynq BootROM begins the boot process. The selected FSBL/boot flow performs the required PS platform initialization, including clocks, MIO and DDR configuration. The bitstream may be configured through the selected boot flow or separately during development (for example, using JTAG).

Before PL initialization accesses DDR3 record pools, the PS DDR controller must be initialized and available.

The ARM verifies:

- PS startup completed.
- DDR3 is available.
- Required PS-to-PL interfaces are enabled.
- Required PL clocks and reset signals are in a known state.
- AXI control and memory paths are accessible.

## 3.3 Phase B — Accelerator Initialization

The ARM accesses the FPGA control/status interface through AXI4-Lite.

The ARM should:

1. Read the accelerator version/capability information.
2. Check the accelerator status and error registers.
3. Configure record-pool base addresses and capacities.
4. Configure the active operating mode/session context as required.
5. Issue the initialization request.
6. Wait for `INIT_DONE` or a reported initialization error.

The FPGA initialization sequence is defined by the order-book design and includes:

- Initialize 1,024 order records and construct the order free list.
- Initialize 1,024 price-level records and construct the price-level free list.
- Clear 2,048 order-ID bucket heads to `NULL`.
- Clear 2,048 price-level bucket heads to `NULL`.
- Initialize BUY/SELL list heads and tails.
- Initialize counts and global metadata.
- Clear event trackers, forwarding buffers and transaction trackers.
- Wait for all required DDR write responses.
- Verify initialization and assert `INIT_DONE` only after success.

`INIT_DONE` and `BOOK_VALID` are different. An empty initialized book may be ready for test input but is not necessarily a synchronized live-market book.

## 3.4 Phase C — Configure the Input Source

The ARM selects one of the following modes:

| Mode | Source | ARM preparation |
|---|---|---|
| `FUNCTIONAL_TEST` | PC via Ethernet TCP | Receive, validate and stage test vectors in DDR3 |
| `LIVE_MARKET_DATA` | UDP multicast | Configure feed session, sequencing, ITCH parser, instrument map and recovery state |
| `MAINTENANCE` | No normal event source | Expose diagnostic/configuration access; normal event submission disabled |

The system must not enable both event sources concurrently.

## 3.5 Phase D — Establish a Trusted Starting State

### Functional test

The ARM validates the uploaded test-vector file. A test defines its initial book state, normally an empty book for the first functional milestone. The ARM assigns a new internal stream-session ID and starts test submission only after the FPGA is initialized.

`TEST_SOURCE_VALID` indicates that the test-vector file passed source validation. It is not `FEED_VALID`.

### Live market data

The ARM establishes the feed session and sequence state. A live order book is not valid merely because the feed is contiguous. The initial book must be populated from a trusted starting state, typically a feed-supported snapshot followed by correctly ordered subsequent events, or another explicitly verified startup procedure.

The FPGA keeps `BOOK_VALID=0` until snapshot loading (if required), integrity checking and post-snapshot event application are complete.

## 3.6 Validity and Readiness Matrix

| Status | Owner | Functional-test mode | Live-feed mode |
|---|---|---|---|
| `INIT_DONE` | FPGA | Required | Required |
| `SYSTEM_READY` | ARM coordination | Required before test submission | Required before live processing |
| `TEST_SOURCE_VALID` | ARM | Applicable | Not applicable |
| `FEED_VALID` | ARM | Not applicable | Required for current feed continuity |
| `BOOK_VALID` | FPGA | Valid after test starting state and events are correctly applied | Valid only after trusted live synchronization and processing |


The host must interpret validity in the context of `ACTIVE_MODE`.

---

# 4. Normal Event Data Flow

## 4.1 ARM Event Preparation

In functional-test mode, the ARM receives a validated test-vector file over Ethernet TCP. In live-feed mode, the ARM receives UDP multicast, processes MoldUDP64 sequencing, parses ITCH messages, applies instrument filtering and normalizes supported events.

The ARM assigns the selected-instrument source feed sequence number and current internal stream-session ID to the normalized event.

The protocol defines:

- 465-bit logical payload.
- 59-byte canonical MSB-first serialized image.
- Seven zero padding bits after the logical payload.
- 256-bit AXI4-Stream interface.
- Two beats per event.

The normalized event `Quantity` field remains 32 bits. The FPGA extends it into 64-bit internal remaining-quantity and price-level aggregate fields.

## 4.2 DDR3 Staging and DMA Submission

The ARM places normalized test/live events in DDR3 staging buffers and performs the required cache-coherency operations for the selected software/DMA configuration.

A candidate aligned staging layout is a 64-byte DMA slot containing the 59-byte canonical image plus five zero slot-padding bytes. This is a proposed staging arrangement, not a change to the canonical event format.

The ARM configures AXI DMA MM2S with the source buffer address and transfer length. DMA batch boundaries must not be assumed to equal individual event boundaries.

A PL framing adapter is required if a batch of 64-byte slots is used. It must remove/ignore slot padding and produce the protocol-defined two-beat event frames with per-event `TKEEP` and `TLAST`.

The exact DMA width-converter topology and batch framing are implementation items to verify in Vivado.

## 4.3 Event Acceptance at FPGA Ingress

The AXI4-Stream handshake accepts a beat when `TVALID && TREADY` on the active clock edge.

For a complete normalized event:

- Beat 0 carries serialized bytes 0–31, `TKEEP=0xFFFFFFFF`, `TLAST=0`.
- Beat 1 carries serialized bytes 32–58, `TKEEP=0x07FFFFFF`, `TLAST=1`.

The FPGA must reserve an event-tracking entry and enough input-frame storage before accepting a complete event frame. It must not treat receipt of the first beat as event acceptance.

If the producer asserts `TVALID` while `TREADY` is low, it must keep `TVALID`, `TDATA`, `TKEEP` and `TLAST` stable until acceptance.

`LAST_ACCEPTED` advances only when the complete frame is accepted and assigned an event-tracking context.

## 4.4 Validation

Validation occurs before any book mutation.

The FPGA checks:

- Correct beat count and event boundary.
- Correct `TKEEP` and `TLAST` placement.
- Zero serialization padding bits and zero unused lanes.
- Supported event code for the active implementation profile.
- Correct field-validity combinations.
- Zero reserved bits.
- Expected internal stream-session ID.
- Semantic requirements for the event type.

The normalized FPGA interface applies exactly six event types: `ADD`, `CANCEL`, `DELETE`, `EXECUTE`, `EXECUTE_WITH_PRICE` and `REPLACE`. `TRADE` (`0x07`) and `TRADE_REVERSAL` (`0x08`) are unsupported normalized event codes and must be rejected. Raw ITCH `P` and `B` messages are sequence-accounted by the ARM and skipped without producing FPGA events.

A malformed frame or invalid event is rejected and reported. Temporary lack of internal resources is not an invalid-event condition; it causes backpressure.

## 4.5 Event Tracking and Ordered Processing

The FPGA uses a provisional 16-entry central event-tracking queue. Each entry should retain at least:

- Internal event tag.
- Internal stream-session ID.
- Source feed sequence number.
- Normalized event type.
- Processing state.
- Publication state.
- Outstanding read/write context.
- Error/completion state.

A 32-bit event tag is the provisional implementation choice. It may be reused only after retirement and after no transaction or forwarding entry retains a reference to it. If optional future status-export records are implemented, their event references must also be released before tag reuse. Wrap-safe age comparison remains an open implementation detail.

Multiple events may have internal lookup and preparation work in flight. Logical publication and retirement remain in acceptance order.

## 4.6 Lookup and Dependency Resolution

The order-ID hash table uses 2,048 BRAM bucket heads and separate chaining to locate order records in DDR3. The price-level hash table uses 2,048 BRAM bucket heads keyed by `(SIDE, PRICE)` to locate price-level records.

The current design uses one outstanding lookup per order lookup engine and one outstanding lookup per price-level lookup engine. Forwarding structures are searched before backing DDR/BRAM state so a younger dependent event observes the newest applicable older published version.

Four provisional 16-entry forwarding structures are maintained:

1. Order-record forwarding.
2. Price-level-record forwarding.
3. Order-bucket-head forwarding.
4. Price-bucket-head forwarding.

Global metadata is maintained in PL registers or equivalent ordered metadata state. A younger event must not observe a partially published older update.

## 4.7 Resource Reservation Before Mutation

The FPGA performs read-only preflight lookup and dependency analysis, then obtains all resources required by the event before it mutates the logical book.

The reservation coordinator grants resources in acceptance order. Reservations are all-or-none; no event holds a partial reservation while waiting for another resource.

The exact maximum number of unique records and buckets touched by each operation, particularly `REPLACE` and empty/new price-level transitions, remains an open implementation item. The initial baseline has no per-event status-report capacity reservation. Event publication and retirement depend on book-state writes and transaction completion; progress and status are read through the AXI4-Lite snapshot interface.

If a required resource is temporarily unavailable, the event waits and backpressure propagates. If a true configured record-pool capacity limit is reached and cannot be satisfied without violating feed order, the event is a capacity fault rather than an indefinite wait.

## 4.8 Update Preparation and Event Semantics

Each event is prepared using the selected protocol semantics:

| Normalized event | Displayed-book action |
|---|---|
| `ADD` | Allocate order; find/create price level; append to the price-level FIFO; update hash/list/aggregates |
| `CANCEL` | Reduce remaining order quantity and corresponding price-level aggregate; remove order if it reaches zero |
| `EXECUTE` | Reduce remaining quantity; use the stored display price only to identify/update the corresponding price-level aggregate |
| `EXECUTE_WITH_PRICE` | Reduce remaining quantity using the executed quantity; source execution-price/Printable fields are not forwarded in the book-only normalized event |
| `DELETE` | Remove the order's full remaining quantity from its price level and lookup structures |
| `REPLACE` | Remove old order ID and create the replacement using inherited side and new ID/price/quantity, preserving protocol-defined priority semantics |

No `TRADE` or `TRADE_REVERSAL` normalized event exists in this project.

## 4.9 Publication

Publication is the event-level logical visibility point.

All changes belonging to one event must become visible consistently across the affected structures:

- Order record(s).
- Price-level record(s).
- Order hash bucket head(s).
- Price-level hash bucket head(s).
- FIFO links.
- Sorted price-level links.
- Global metadata and counts.

A younger event may consume the complete published state of an older event. It must not consume a partial update.

`LAST_PUBLISHED` advances only in acceptance order after the complete logical event update is published.

Publication does not require every DDR writeback to have completed. Forwarding entries may hold newer published versions than DDR.

## 4.10 DDR Writeback and Retirement

Order and price-level records use 32-byte fixed-size records. The dedicated PL record-memory master uses a 64-bit AXI data path; one record occupies four 64-bit beats.

Up to four outstanding reads and four outstanding writes are provisional concurrency limits. AXI transaction tracking must associate each response with its transaction context and originating event.

Forwarding entries must not be released until the corresponding DDR write succeeds and all dependent references are safe. Same-record write ordering must prevent an older version from overwriting a newer version.

An event retires only after all required book-state write responses, dependent operations and event-specific internal completion conditions have succeeded. Retirement advances in acceptance order and does not depend on status delivery or an S2MM transfer.

`LAST_RETIRED` is therefore stronger than DMA completion or stream acceptance.

## 4.11 FPGA-to-ARM Progress and Status

The FPGA exposes book summary values, validity, errors, counters and the three progress watermarks.

The initial PL-to-ARM observation path exposes ordered progress, occupancy, counters and coherent displayed-book summary through the AXI4-Lite snapshot bank. Live `STATUS`/`ACTIVE_MODE` and the sticky first-error register set are read separately; they are not members of the coherent snapshot bank. No per-event report queue or S2MM channel is required by the initial baseline. Optional future bulk S2MM status export would require a separately approved interface definition and is not a dependency of event publication or retirement.

---

# 5. Backpressure and Resource Exhaustion

## 5.1 Principle

Backpressure preserves event integrity when a downstream stage temporarily cannot accept more work. Temporary resource exhaustion must reduce throughput rather than corrupt the order book.

A true capacity fault or loss of feed continuity is different: it requires an explicit error/validity/recovery response.

## 5.2 Resource Inventory

| Resource | Initial capacity | Behaviour when full |
|---|---:|---|
| Event-tracking queue | 16 entries, provisional | Stop accepting another complete event frame |
| Order-record forwarding buffer | 16 entries, provisional | Wait for safe release after writeback/dependency completion |
| Price-level forwarding buffer | 16 entries, provisional | Wait for safe release |
| Order-bucket forwarding buffer | 16 entries, provisional | Wait for safe release |
| Price-bucket forwarding buffer | 16 entries, provisional | Wait for safe release |
| Outstanding DDR reads | 4, provisional | Queue/stall new read issue |
| Outstanding DDR writes | 4, provisional | Queue/stall new write issue |
| Order records | 1,024 | True capacity fault if a required allocation cannot be made in legal order |
| Price-level records | 1,024 | True capacity fault if a required allocation cannot be made in legal order |
| Input-frame storage | To be finalized | Deassert `TREADY` before accepting a frame without storage |
| Status snapshot storage | AXI4-Lite snapshot bank | Preserve a coherent snapshot until software releases it; notification may be coalesced only under monotonic watermark rules |

The four forwarding structures are independently tracked. The capacities above are provisional and must be validated through simulation and hardware measurement.

## 5.3 FPGA Input Backpressure

The FPGA deasserts `TREADY` when it cannot safely accept another complete event because of:

- Event-tracker exhaustion.
- Input-frame storage exhaustion.
- Reservation or forwarding pressure.
- Required processing-state capacity.
- Downstream pipeline backpressure.

The producer must maintain AXI4-Stream signal stability while stalled. No accepted event may be silently dropped, overwritten or reordered.

## 5.4 ARM-Side Buffering: TCP Test versus UDP Live Feed

In functional-test mode, the PC-to-ARM TCP connection can use TCP flow control. The ARM may stop reading or otherwise apply backpressure when its bounded test-upload buffer is full, subject to the test-transfer application protocol.

In live-feed mode, the UDP multicast publisher cannot be slowed by the FPGA's `TREADY`. The ARM must continue receiving into bounded buffers while the PL is stalled. If the ARM cannot retain all required messages, feed continuity is no longer guaranteed; it must clear `FEED_VALID`, stop forwarding later events and perform retransmission or snapshot recovery.

A TCP test upload does not eliminate the need for FPGA backpressure or DMA buffer ownership management.

## 5.5 Forwarding-Buffer Exhaustion

A forwarding entry must not be overwritten while it contains a published version still needed by a dependent event or a version whose backing DDR write has not succeeded.

If a buffer is full:

1. Stop granting reservations that need that buffer.
2. Keep the waiting event unmodified.
3. Allow older eligible writebacks and dependencies to complete.
4. Release entries only when write and dependency conditions are satisfied.
5. Re-evaluate the waiting event.

## 5.6 DDR Transaction Limits

The initial design permits up to four outstanding reads and four outstanding writes. When the corresponding transaction slots are full, additional requests wait.

Read and write arbitration and transaction accounting remain independent, but both classes share DDR-controller resources and can contend for bandwidth.

## 5.7 Record-Pool Capacity

Resource accounting during in-flight reservation is:

`FREE + RESERVED + ACTIVE = 1024`

When no reservations are pending:

`FREE + ACTIVE = 1024`

A temporary reservation conflict is a stall. A true 1,025th active order requirement in a 1,024-order configuration is a capacity fault. The design must not wait for a younger or later DELETE to bypass feed order and free a record.

## 5.8 Reservation and Deadlock Prevention

The central reservation coordinator grants reservations in acceptance order. It performs all-or-none resource acquisition after read-only lookup/preflight. No younger event bypasses an older event's reservation request in the initial design.

This can cause head-of-line blocking, but simplifies ordering and avoids partial-reservation deadlock. Any future bypass policy requires a separately verified dependency and ordering proof.

## 5.9 Optional Future Status-Export Buffer Pressure

Progress notifications may be coalesced only when a later monotonic watermark supersedes an earlier notification and software can still obtain the complete state from the coherent snapshot bank. The initial baseline does not generate per-event status reports.

The initial book-only design does not require per-event status reports or an S2MM status queue; progress and coherent status are read through the AXI4-Lite snapshot/status interface. If bulk status export is added later, its capacity and overflow policy must be defined in a separate interface revision and it must not block AXI responses needed for event progress.

## 5.10 Backpressure Observability

Expose or measure:

- Event queue occupancy and high-water mark.
- Each forwarding-buffer occupancy and high-water mark.
- Outstanding DDR reads/writes.
- Input `TREADY` low cycles.
- Buffer-full cycles and resource-stall cycles.
- Record-pool free/active/reserved counts.
- ARM live-feed recovery-buffer occupancy and overflow count.
- Snapshot capture/release state and snapshot-read errors; optional future S2MM status-export occupancy only if that interface is separately approved.

---

# 6. Error Detection and Recovery Data Flow

## 6.1 Recovery Principle

The system must never report a current valid order book when it cannot establish that the displayed state represents the correct market-data history.

Temporary resource pressure causes backpressure. A recoverable feed gap calls for retransmission. An uncertain internal book state requires invalidation and reconstruction.

## 6.2 Independent Validity Domains

| Indicator | Owner | Meaning |
|---|---|---|
| `FEED_VALID` | ARM | Live MoldUDP64 session and feed sequence continuity are trusted |
| `TEST_SOURCE_VALID` | ARM | Uploaded functional test-vector source passed validation |
| `BOOK_VALID` | FPGA | Displayed order book is a trustworthy reconstruction for the active mode/epoch |


These indicators must not be inferred from one another. `ACTIVE_MODE` provides the context for interpreting source validity.

## 6.3 Network and Feed Errors

The ARM detects UDP receive loss, malformed MoldUDP64 packets, sequence gaps, duplicates, out-of-order arrivals, session transitions and recovery-buffer overflow.

For a feed sequence gap:

1. Clear `FEED_VALID`.
2. Request invalidation of the current live `BOOK_VALID` state through the control interface; the FPGA remains the owner that clears the flag because the displayed book no longer represents the current feed position.
3. Stop forwarding later selected-instrument events.
4. Buffer later messages within bounded capacity.
5. Request missing messages from the configured re-request service when available.
6. Validate recovered session, sequence range, framing and message order.
7. Apply recovered messages exactly once and in order.
8. Reconcile buffered messages.
9. Re-establish feed continuity and coordinate FPGA catch-up before the current book is reported valid.

A duplicate message must not generate a second normalized event. An out-of-order later message may be buffered but must not be forwarded before the missing earlier messages are resolved.

A new MoldUDP64 session is a feed lifecycle transition. The previous in-memory book must not automatically be treated as current for the new session.

## 6.4 ITCH Parsing and Instrument Errors

The ARM validates ITCH message lengths, field encodings and message-specific semantics before normalization. A malformed message is not partially parsed and forwarded.

Known, correctly framed message types explicitly excluded from the FPGA path still consume their feed sequence positions. An unknown type must not be silently skipped; the ARM stops affected event forwarding and applies the conservative validity/recovery policy.

A stale or unknown Stock Locate mapping must not be guessed. The ARM records the error and prevents incorrectly identified events from reaching the FPGA.

## 6.5 Normalized-Event Interface Errors

The FPGA validates event framing, `TKEEP`, `TLAST`, padding, reserved bits, field-validity rules, supported event code and stream-session ID before mutation.

If event framing/alignment is lost or cannot be trusted, the FPGA stops acceptance. If accepted event history or book state may be incomplete, it clears `BOOK_VALID`, stops publication and enters coordinated recovery.

Unsupported event types in the first book-only milestone must be rejected and reported; they must not be silently applied as another operation.

## 6.6 Order-Book Processing Errors

Examples include duplicate active order IDs, unknown required order IDs, quantity underflow/overflow, invalid pointer values, broken hash/queue/list links, aggregate mismatch and failed all-or-none update preparation.

A deterministic semantic rejection discovered during read-only preflight (for example, a duplicate active order ID, unknown referenced order or quantity greater than the known remaining quantity) is rejected before mutation. The prior displayed-book snapshot and `BOOK_VALID` remain unchanged, and the event is reported as `REJECTED`. This is not a state-corruption fault. The ARM separately decides whether feed continuity and parser integrity remain trustworthy.

A configured-capacity fault, pointer/list/aggregate inconsistency, partial state-mutation failure or AXI memory error means the reconstructed state may no longer be trusted. The initial implementation uses the fail-stop policy:

1. Prevent the unsafe event from being published as a valid state transition.
2. Record event tag, stream session, feed sequence and error details.
3. Stop new event acceptance and further publication.
4. Clear `BOOK_VALID`.
5. Drain/account for outstanding AXI transactions.
6. Discard unpublished younger work.
7. Reinitialize and reconstruct from a trusted starting point.

The initial design does not implement rollback of partially issued DDR writes.

## 6.7 DDR and AXI Errors

An unsuccessful read response prevents dependent logic from using an unverified record image. An unsuccessful write response makes backing-memory state uncertain and is fatal for the initial book implementation.

The FPGA records transaction ID, event tag, record pool/index and response status. It stops unsafe publication, clears `BOOK_VALID`, prevents unsafe forwarding-entry release and resolves or safely terminates outstanding transactions before memory state is reused.

A transaction timeout is a memory-system fault, not normal resource pressure. Clearing a transaction tracker without accounting for a possible late response is prohibited.

## 6.8 DMA and Status-Access Errors

MM2S completion is distinct from event acceptance and event retirement. If MM2S fails during an event/batch, ARM/FPGA determine which complete event frames were accepted using session and progress context. The ARM must not blindly replay an entire batch because some events may already have been accepted.

A failed or incoherent AXI4-Lite progress/status snapshot prevents the ARM from assuming the requested completion state has been observed; it does not retroactively change a successfully retired book event. Register/snapshot access faults are diagnosed separately from book-state faults. Optional future S2MM export faults are handled only if that capability is separately implemented.

DMA reset must follow the configured IP's reset procedure and be coordinated with accelerator/stream state. Buffer and descriptor ownership must remain explicit.

## 6.9 Recovery Levels

| Level | Trigger | Response |
|---|---|---|
| 1 — Local resource recovery | Temporary queue, forwarding, transaction or backpressure pressure | Wait, complete older work, release safe resources and resume; no book reconstruction if integrity remains certain |
| 2 — Incremental feed recovery | Recoverable MoldUDP64 sequence gap | Stop forwarding, re-request missing messages, apply in sequence, reconcile buffered data and restore feed continuity |
| 3 — Full reconstruction | Unavailable gap, overflow, session restart or uncertain FPGA book state | Keep book invalid, initialize/load trusted snapshot or starting point, replay subsequent events in order and verify synchronization |

## 6.10 Snapshot and Replay

The current project convention is that the snapshot synchronization sequence denotes the last feed message already represented by the snapshot. The first subsequently applied message is therefore `snapshot_sequence + 1`. This convention must be checked against the actual snapshot service's documented cutover semantics before implementation.

Messages received during snapshot acquisition must be buffered and reconciled against the synchronization boundary.

Snapshot loading uses a dedicated loading interface or memory region, not the normal incremental event stream. The transfer must include an expected entry count and an agreed integrity value. The checksum algorithm, field coverage, record layout, framing and completion handshake remain open.

`BOOK_VALID` remains zero until the complete snapshot is loaded, entry count and integrity checks pass, and all required post-snapshot events are applied contiguously.

## 6.11 Coordinated Recovery State Flow

```text
RUNNING
   |
   v
ERROR_DETECTED
   |
   v
STOP_NEW_INPUT / STOP_PUBLICATION
   |
   v
CAPTURE_ERROR_CONTEXT + UPDATE VALIDITY
   |
   v
RESOLVE OR TERMINATE DMA / AXI WORK SAFELY
   |
   v
SELECT LOCAL / INCREMENTAL / FULL RECOVERY
   |
   v
REINITIALIZE OR REBUILD AS REQUIRED
   |
   v
REPLAY / RECONCILE IN ORDER
   |
   v
VERIFY FEED, BOOK AND SESSION STATE
   |
   v
RESUME ONLY WHEN REQUIRED VALIDITY CONDITIONS HOLD
```

The ARM owns feed continuity and recovery selection. If feed continuity is lost, the ARM requests book invalidation; the FPGA performs the `BOOK_VALID` transition because it owns that status. The FPGA owns its processing state and book validity. Neither component may assert a validity indicator owned by the other.

## 6.12 Error Diagnostics

The ARM should retain feed session, expected/received sequence, gap range, ITCH type/length, Stock Locate, recovery-buffer occupancy and overflow status.

The FPGA should retain error code/source, event tag, stream-session ID, feed sequence, event type, order ID where relevant, record index, AXI transaction ID/response and pipeline state.

A sticky error indication and explicit acknowledgement/clear protocol are recommended. A routine status read should not erase the primary diagnostic.

---

# 7. Reset, Shutdown and Operational Modes

## 7.1 Operating Modes

| Mode | Purpose | Input source |
|---|---|---|
| `INITIALIZATION` | Prepare PS, DDR, DMA and accelerator | None |
| `FUNCTIONAL_TEST` | Run deterministic/random test vectors | PC via Ethernet TCP to ARM |
| `LIVE_MARKET_DATA` | Reconstruct a live feed book | UDP multicast through ARM |
| `MAINTENANCE` | Inspect/configure/diagnose without normal event processing | No normal event source |

Only one event source is enabled in a stream epoch.

## 7.2 Lifecycle States

The conceptual system lifecycle states are:

`POWERED_OFF → PLATFORM_STARTUP → ACCELERATOR_INITIALIZATION → SOURCE_CONFIGURATION → SYNCHRONIZATION → READY → RUNNING`.

Controlled transitions may enter `QUIESCING`, `RESETTING`, `RECOVERING`, `SHUTTING_DOWN` or `FAULT`. The PL-visible operational flags are the `STATUS` bits defined in `arm_fpga_interface.md`; the transition names here describe lifecycle states, not an alternate register-bit namespace.

The ARM coordinates global mode selection. The FPGA reports its initialization, processing and error state. These need not be implemented as one physical state machine.

## 7.3 Graceful Accelerator Reset

A graceful reset is requested while the system can stop and drain work safely.

1. ARM stops scheduling new DMA batches.
2. ARM stops forwarding new source events; for live UDP, reception/buffering continues within bounded limits.
3. FPGA stops accepting new event frames.
4. Accepted events are drained where processing remains healthy.
5. `LAST_RETIRED` catches up with accepted work and all required event-tracker, forwarding and memory transactions are accounted for.
6. `BOOK_VALID` is cleared before the book is reinitialized.
7. DMA and accelerator reset operations are coordinated.
8. FPGA record pools, bucket tables, metadata and pipeline state are reinitialized.
9. ARM assigns a new internal stream-session ID.
10. The source is revalidated/re-synchronized and normal submission resumes only after readiness checks.

Watermark equality alone is not sufficient to prove the design is drained; event tracker, AXI transactions, forwarding dependencies and DMA source-buffer ownership must also be checked.

## 7.4 Emergency Reset

For a fatal condition, the system does not attempt to finish unsafe pending work. It stops acceptance and publication, clears `BOOK_VALID`, records error context, resolves or safely terminates outstanding transactions, resets affected DMA/accelerator components and reconstructs the book from a trusted starting point.

The ARM must establish the accepted/published/retired position before deciding what can be replayed. It must not blindly resend an entire DMA batch.

## 7.5 Reset Scope

| Reset scope | Effect/requirement |
|---|---|
| Accelerator-local reset | Processing context may be lost; treat book as invalid unless retained state is explicitly proven consistent |
| MM2S reset | Establish which complete events were accepted; if stream boundary is uncertain, reconstruct |
| S2MM reset | S2MM is not part of the initial baseline; the coherent AXI4-Lite snapshot is recaptured after reset if status is needed |
| FIFO/stream reset | Reject incomplete frames; restore framing/session agreement before input resumes |
| PL subsystem reset | Treat book as invalid unless retention is explicitly designed and verified |
| PS application restart | Inspect hardware, DMA, session and watermark state; first implementation should conservatively reconstruct if consistency cannot be proved |
| Full board reset/power cycle | Previous book unavailable until full startup and market synchronization |

Reset assertion/deassertion must be designed for each relevant clock domain. Resetting one component must not be assumed to reset DDR3 or every other component.

## 7.6 Controlled Shutdown

1. Stop new input submission.
2. Drain accepted FPGA work where safe.
3. Complete/account for outstanding memory transactions.
4. Capture the required coherent book-progress/status snapshot and diagnostic context.
5. Stop DMA channels according to the configured IP procedure.
6. Capture watermarks and diagnostics.
7. Stop or disable the active source application.
8. Mark the book unavailable unless a verified persistent checkpoint mechanism exists.
9. Enter maintenance or power-off state.

The initial project does not define a persistent order-book checkpoint that can be assumed safe across power cycles.

## 7.7 Functional-Test to Live-Feed Transition

1. Stop test submissions.
2. Drain accepted events and complete required transactions/status accounting.
3. Clear `BOOK_VALID`.
4. Reinitialize the accelerator.
5. Assign a new internal stream-session ID.
6. Disable test source and configure live UDP/MoldUDP64 reception.
7. Establish feed sequence continuity and trusted starting state.
8. Load snapshot/replay as required.
9. Assert `BOOK_VALID` only after live synchronization and FPGA catch-up.

The test book must not be carried into live operation as though it represented the market.

## 7.8 Live-Feed to Functional-Test Transition

1. Stop forwarding live normalized events.
2. Drain accepted work where safe and complete required status accounting.
3. Stop live submission and invalidate the live book.
4. Reinitialize processing state and buffers.
5. Assign a new stream epoch.
6. Receive and validate test data over Ethernet TCP.
7. Establish the defined test initial state and enable functional-test processing.

Live and test events must never be mixed in one stream epoch.

## 7.9 Stale-Data Protection

The 32-bit internal stream-session ID distinguishes logical processing epochs. The FPGA accepts only events whose session ID matches the active configured epoch.

Old DDR buffers, DMA descriptors, FIFO contents and reports may physically remain after a partial reset. The ARM and FPGA must ensure that stale items cannot be interpreted as new-session data. Session-ID reuse is prohibited while stale references may still exist. The exact wraparound/reinitialization policy remains open.

---

# 8. Operational Monitoring and Status Reporting

## 8.1 Purpose and Ownership

The monitoring path is separate from the normalized-event data path. The ARM owns source/feed status and DMA control. The FPGA owns book validity, event progress and PL resource/error counters. The host consumes a coordinated view.

| Information | Authoritative owner |
|---|---|
| Live feed session/sequence continuity | ARM |
| `FEED_VALID` | ARM |
| `TEST_SOURCE_VALID` | ARM |
| `BOOK_VALID` | FPGA |
| Event acceptance/publication/retirement | FPGA |
| PL buffer and forwarding occupancy | FPGA |
| DDR record-master transaction status | FPGA |
| DMA channel status and buffer ownership | ARM/DMA |
| UDP/recovery-buffer status | ARM |
| Host test/reference comparison | Host application |

## 8.2 Global Operational Status

The software and PL status model distinguishes ARM-owned orchestration state, PL-owned `STATUS` register bits, and separately latched diagnostics. These are not interchangeable status namespaces.

| Status item | Meaning | Owner / source |
|---|---|---|
| `ACTIVE_MODE` | Currently applied functional-test, live-feed or maintenance mode | PL readback of ARM-staged configuration |
| `SYSTEM_READY` | All components required by the active mode are initialized/configured | ARM coordination state |
| `INIT_DONE` | PL initialization completed successfully | PL `STATUS` bit 0 |
| `BUSY` | PL has internal processing or initialization work in progress | PL `STATUS` bit 1 |
| `QUIESCED` | PL stopped accepting new complete event frames at a legal frame boundary | PL `STATUS` bit 2 |
| `DRAINED` | Accepted work, required writes and tracked DDR responses have completed/accounted | PL `STATUS` bit 3 |
| `FAULT` | Fatal or latched accelerator fault requires recovery | PL `STATUS` bit 4 |
| `BOOK_VALID` | PL-owned displayed-book validity | PL `STATUS` bit 5 |
| `SNAPSHOT_VALID` | A coherent snapshot bank is available | PL `STATUS` bit 6 / snapshot status |
| `CONFIG_VALID` | Active configuration passed validation and was applied | PL `STATUS` bit 7 |
| `FEED_VALID` / `TEST_SOURCE_VALID` | Active input source/session is trustworthy in its operating mode | ARM coordination state |
| `ERROR_CODE` and error context | First fatal error captured since the last `ERROR_ACK`; later faults do not overwrite the primary context | Separate PL diagnostic registers outside the snapshot bank |

`SYSTEM_READY` and `BOOK_VALID` are not synonyms. An accelerator may be initialized and ready to receive a trusted starting state while the displayed book is not yet valid. `QUIESCED` is not equivalent to `DRAINED`; see `arm_fpga_interface.md` for the register-level contract.

## 8.3 Validity Status

The ARM and host interpret source validity in the context of `ACTIVE_MODE`:

- Functional test: `TEST_SOURCE_VALID` applies; `FEED_VALID` is not applicable.
- Live feed: `FEED_VALID` applies; `TEST_SOURCE_VALID` is not applicable.
- Both modes: `BOOK_VALID` is required before reporting a valid displayed book.


## 8.4 Progress Watermarks

The FPGA exposes three ordered progress watermarks:

| Watermark | Meaning |
|---|---|
| `LAST_ACCEPTED` | Latest complete normalized event accepted at FPGA ingress |
| `LAST_PUBLISHED` | Latest contiguous event whose complete logical update is visible to eligible younger events |
| `LAST_RETIRED` | Latest contiguous event whose required book-state writes and event-specific internal completion conditions have succeeded |

The conceptual ordering within one stream epoch is:

`LAST_RETIRED ≤ LAST_PUBLISHED ≤ LAST_ACCEPTED`.

The comparison is by FPGA acceptance/event-tag order, not by requiring consecutive MoldUDP64 feed sequence values. Each watermark is associated with stream-session ID, event tag and source feed sequence context. The event-tag wraparound policy must prevent reuse while references remain outstanding.

| Watermark | Proves | Does not prove |
|---|---|---|
| `LAST_ACCEPTED` | Complete event entered FPGA processing | Book update is applied |
| `LAST_PUBLISHED` | Complete logical update is visible | DDR writeback is complete |
| `LAST_RETIRED` | Required book-state writes and event-specific internal completion conditions completed | Host consumed every diagnostic result |

DMA MM2S completion and AXI4-Stream beat acceptance are separate events. Neither substitutes for `LAST_RETIRED`; the initial status interface exposes retirement through the coherent progress snapshot.

## 8.5 Event Counters

Recommended counters include:

- Events accepted, published, retired and rejected.
- Events in progress.
- Counts by normalized event type.
- Input framing errors and event-processing errors.
- ARM UDP packets/messages received, duplicates, gaps, re-requests and parser errors.
- Selected-instrument events and normalized events generated/submitted.

Event-type counters use the current normalized names: `ADD`, `EXECUTE`, `EXECUTE_WITH_PRICE`, `CANCEL`, `DELETE` and `REPLACE`. The older generic term `MODIFY` is not a normalized event in the current protocol.

## 8.6 Resource and Backpressure Monitoring

Expose current occupancy and high-water marks where practical for:

- 16-entry event tracker (provisional).
- Four 16-entry forwarding buffers (provisional).
- Up to four outstanding DDR reads and four writes (provisional).
- Order and price-level record pools.
- Input-frame buffers; optional future status-export buffers only if separately approved.

Expose stall cycles by cause where practical: `TREADY` low, event tracker full, forwarding resource full, DDR transaction slot exhausted and memory dependency stall. Optional future status-export pressure is measured separately only if that capability is implemented.

Record accounting during in-flight reservations must satisfy:

`FREE + RESERVED + ACTIVE = CAPACITY`.

## 8.7 DDR, AXI and DMA Monitoring

The FPGA should expose reads/writes issued/completed/errors, current and maximum outstanding counts, and transaction-resource stall cycles.

The ARM tracks the initial MM2S channel state: idle/active/completed/error, programmed transfer length, buffer/descriptor context and software-versus-DMA buffer ownership. S2MM tracking is added only if a future status-export interface is approved.

A buffer must not be reused while DMA owns it. Cache synchronization must follow the selected ARM software and DMA memory configuration.

## 8.8 Error and Order-Book Summary Monitoring

The error record should include error code/source, event tag, stream-session ID, source feed sequence, event type, order ID if applicable, record index, AXI transaction ID/response and pipeline state.

Book summary monitoring should include active order counts, active price-level counts, best bid, best ask, spread and selected depth. Empty-side conditions must be represented explicitly; a missing best price is not a real zero-priced level.

Summary values should be associated with a defined published/retired watermark or captured as one coherent snapshot. The host must not combine best bid from one logical version with best ask from another.

## 8.9 Performance Monitoring

Processing throughput is calculated from successfully retired events over a defined interval:

`Processing throughput = ΔEVENTS_RETIRED / Δtime`.

Record both acceptance and retirement rates. The benchmark must state clock frequency, event mix, book occupancy, input pattern, measurement interval and whether host-transfer overhead is included.

The initial FPGA latency boundary is complete event acceptance at hardware ingress to the point at which the corresponding order-book update is committed and completion status is available internally. Ethernet, ARM parsing, DMA setup and host comparison are measured separately as end-to-end stages.

Capture average and maximum observed latency plus a distribution/histogram where feasible. Do not claim a worst-case bound without a justified design and measurement method.

Vivado implementation reports, not runtime registers, provide LUT/FF/BRAM/DSP use, timing slack and timing-closure evidence.

## 8.10 Status Collection

Use a combination of:

- Periodic AXI4-Lite polling for stable/diagnostic status.
- Interrupts for significant state transitions, fatal errors and DMA events.
- Optional bulk S2MM status records only if a non-trade requirement is approved; the current baseline uses AXI4-Lite/control status for progress and errors.

The AXI4-Lite snapshot/status register contract is defined in `arm_fpga_interface.md`. Any optional future S2MM status-export format, queue depth, TLAST/descriptor relationship, overflow, acknowledgement and timeout policy requires a separately approved interface revision. An interrupt handler should acknowledge/capture essential state; lengthy recovery should occur outside the short handler.

## 8.11 Coherent Status Snapshot

Related registers can change while the ARM reads them. The interface should provide a status-snapshot request/acknowledgement mechanism or equivalent coherent-read protocol.

The coherent snapshot captures related progress watermarks, event counters, resource occupancy and displayed-book summary from one logical capture point. Live `STATUS`, `ACTIVE_MODE` and the sticky first-error diagnostic registers are outside the snapshot bank and are read separately. The first-error register set remains stable until `ERROR_ACK`; acknowledging it does not clear `FAULT`, restore `BOOK_VALID` or resume acceptance. Captured snapshot-bank values remain stable until software releases the snapshot.

If a 64-bit value is exposed through multiple 32-bit registers, the protocol must prevent torn reads that combine words from different update instants.

## 8.12 Counter Reset and Saturation Policy

Counter clear behaviour must be explicit. Diagnostic counters should preferably saturate rather than silently wrap. Current occupancy is live state; high-water marks remain until explicit clear or reinitialization. Benchmark counters use a defined measurement epoch and clearing them must not change the order book.

Exact widths, access semantics, clear/acknowledgement rules and snapshot registers belong in `arm_fpga_interface.md`.

---

## 8.13 Verification Mapping

The end-to-end lifecycle is covered by the `SYS-*` tests in `../verification/verification_plan.md` v0.21. `SYS-002` verifies the functional PC-to-ARM-to-DMA-to-PL path; `SYS-003` verifies burst/backpressure behaviour; `SYS-004` checks validity ownership; `SYS-005` and `SYS-006` cover graceful and fatal recovery; and `SYS-008` checks accepted/published/retired progress. These tests complement, and do not replace, the detailed PL checks in `order_book_design.md` and register-level tests in `arm_fpga_interface.md`.

# 9. Open Implementation Items and Verification Dependencies

## 9.1 Open Items

| ID | Open item | Responsible document / activity |
|---|---|---|
| DF-01 | Ethernet TCP test-file header, versioning, framing and checksum algorithm | `software_architecture.md` / test harness |
| DF-02 | Exact DMA batch framing, 64-byte staging adapter and TLAST generation | `hardware_architecture.md` / Vivado integration |
| DF-03 | DMA memory-side width conversion and HP topology | Vivado block design |
| DF-04 | Proposed AXI4-Lite register map and mode-control handshake | `arm_fpga_interface.md` v0.5; Vivado address segment remains open |
| DF-05 | Proposed progress snapshot encoding and event-tag/session rollover policy | `arm_fpga_interface.md` v0.5 / `order_book_design.md`; RTL verification remains open |
| DF-06 | Optional future S2MM status-export encoding, queue depth, overflow and acknowledgement, if approved | Separate interface revision; not an initial-baseline dependency |
| DF-07 | Proposed atomic status snapshot mechanism and multiword register-read rules | `arm_fpga_interface.md` v0.5; implementation verification remains open |
| DF-08 | Exact reset wires, sequencing and clock-domain reset release | `hardware_architecture.md` / Vivado |
| DF-09 | DMA termination and outstanding transaction recovery procedure | `hardware_architecture.md` / `arm_fpga_interface.md` |
| DF-10 | Input-frame capacity and AXI4-Lite snapshot retention | Simulation and implementation measurement; any future S2MM capacity is separately specified |
| DF-11 | Per-event maximum unique-record/bucket reservation counts | `order_book_design.md` |
| DF-12 | Feed-provider retransmission and snapshot service details/cutover | Provider specification and `market_data_protocol.md` |
| DF-13 | Snapshot record layout, checksum coverage and loader handshake | Protocol/interface design |
| DF-14 | ARM recovery-buffer sizes and timeouts | `software_architecture.md` |
| DF-15 | Proposed mode encoding and source-validity ownership | `arm_fpga_interface.md` v0.5; actual register instantiation remains open |
| DF-16 | Performance counter selection and benchmark windows | `performance_report.md` / verification |
| DF-17 | Phase 1 TCP/IP stack, Ethernet driver and live-feed runtime decision | `software_architecture.md` |
| DF-18 | Exact test-container and host result-return protocol | `software_architecture.md` / test harness |

## 9.2 Verification Dependencies

The data-flow implementation should be verified with:

1. PC TCP upload of valid, malformed, truncated and integrity-failing test-vector files.
2. Exact shared ARM/SystemVerilog golden vectors for the 465-bit payload, 59-byte image and 256-bit two-beat framing.
3. DMA batch framing across multiple events and arbitrary backpressure.
4. Full event processing compared with the independent Python reference model.
5. Queue/forwarding/transaction exhaustion without data loss or partial mutation.
6. UDP sequence gap, duplicate, out-of-order, retransmission and recovery-buffer overflow tests.
7. Invalid event, order-book invariant, DDR response and DMA failure injection.
8. Graceful reset and emergency reset at different pipeline stages.
9. Test/live mode transitions and stale-session event/staging-buffer rejection.
10. Watermark, status snapshot, counter and DMA completion distinction tests.
11. Snapshot loading, integrity failure and post-snapshot replay tests when implemented.
12. Performance measurement that separates source/network, ARM normalization, MM2S transfer, FPGA processing and AXI4-Lite snapshot/status observation time.

## 9.3 Completion Criteria

This document is ready to guide implementation when every selected path has a corresponding testbench or software test plan, the proposed interface encodings are frozen in RTL/software headers and the physical hardware topology is verified in Vivado. A selected design direction is not evidence of implementation or successful verification.

---

# References and Related Documents

System integration, lifecycle, reset, recovery and mode-transition tests are coordinated by `../verification/verification_plan.md` v0.21.

1. Project `system_requirements.md` v0.11 — scope, requirements, operating modes, validity, observability and verification.
2. Project `market_data_protocol.md` v1.3 — ITCH/MoldUDP64 semantics, normalized event format, serialization, progress semantics and recovery contract.
3. Project `hardware_architecture.md` v0.10 — Zynq PS/PL partition, AXI/DMA topology, DDR3/BRAM placement, clocks and reset architecture.
4. Project `software_architecture.md` v0.6 — ARM software modules, feed sequencing, DMA/buffer ownership and recovery coordination.
5. Project `order_book_design.md` v0.7 — record layouts, lookup structures, event updates, forwarding, reservation, publication, retirement and invariants.
6. AMD, Zynq-7000 SoC Technical Reference Manual (UG585) — PS startup, DDR and PS–PL interfaces.
7. AMD, AXI DMA Product Guide (PG021) — MM2S/S2MM, DMA reset, clocking and transfer behaviour.
8. Digilent, Arty Z7 board documentation — board Ethernet, DDR3 and Zynq platform resources.

---

**End of document — Version 0.6**
