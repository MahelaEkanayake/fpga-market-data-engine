# Software Architecture

**Project:** FPGA-Accelerated Real-Time Financial Market-Data Processing Engine
**Document:** `software_architecture.md`
**Version:** 0.6

**Status:** Initial ARM PS software design — Phase 1 execution model proposed; live-feed platform and network-stack choices open
**Target platform:** Digilent Arty Z7-20 / Zynq-7020 (`XC7Z020-1CLG400C`)
**Processor:** Dual-core ARM Cortex-A9
**Date:** 15 December 2026

**Maintenance note:** Version 0.6 aligns current references and the ARM/PL control, DMA and status ownership descriptions with the 15 December 2026 interface baseline. Version 0.5 removes obsolete trade-statistics diagnostics and resolves the duplicate section heading. Version 0.4 aligned ARM normalization and feed routing with the six-operation normalized-event contract. The FPGA receives only six normalized book operations; trade-only source messages are sequence-accounted and skipped. Runtime and network-stack choices remain open.

**Aligned documents:** `system_requirements.md` v0.11; `market_data_protocol.md` v1.3; `hardware_architecture.md` v0.10; `data_flow.md` v0.7; `order_book_design.md` v0.7; `arm_fpga_interface.md` v0.5

---

## Document Status and Conventions

This document specifies the software-side organization of the Zynq Processing System (PS). It defines software responsibilities, modules, data paths, execution responsibilities, memory/DMA ownership, feed processing, operating modes, status and recovery coordination.

It is a design baseline, not a statement that the software has already been implemented or tested.

The following labels distinguish the strength of each statement:

- **Selected project behaviour** — required by the current requirements and protocol baseline.
- **Proposed software design** — the recommended structure for implementation.
- **Provisional** — a design parameter or execution arrangement that requires validation.
- **Open decision** — a choice that must be made before the relevant implementation is frozen.
- **Implemented / Verified** — reserved for later updates supported by code and repeatable evidence.

### Revision history

| Version | Description |
|---|---|
| 0.6 | Aligned current document references and PS/PL/DMA ownership terminology with the 15 December 2026 contract baseline; no event ABI change. |
| 0.5 | Corrected trade-statistics terminology, incomplete diagnostics text and duplicate verification heading; aligned references with current contract documents. |
| 0.4 | Aligned ARM feed routing, semantic validation and normalization with the six-operation book-only profile (`market_data_protocol.md` v1.1); removed trade-statistics, Match Number ledger and reversal paths. |
| 0.3 | Added verification-plan traceability for test-container validation, golden vectors, DMA buffer ownership/cache tests, control/status services, feed sequencing/recovery and host-to-FPGA functional acceptance; runtime choices remain open as previously stated. |
| 0.2 | Added `arm_fpga_interface.md` v0.1 as the owner of the proposed register ABI, DMA/accelerator separation, snapshot and progress interface; retained runtime, network-stack and S2MM implementation choices as open. |
| 0.1 | Initial software architecture for functional-test and later live-feed modes; defines ARM software components, execution responsibilities, buffer ownership, DMA/control interaction, recovery and open platform decisions. |

## Diagram references

Software-specific test cases, execution evidence and acceptance gates are defined in [Verification Plan](../verification/verification_plan.md) v0.22.

![ARM PS software architecture](../../diagrams/10_software_architecture.svg)

![Live-feed sequencing before instrument filtering](../../diagrams/11_feed_sequence.svg)

The diagrams show logical software components and their relationships. They do not imply that an operating system, TCP/IP stack, interrupt model, or final driver implementation has already been selected.

---

# 1. Purpose and Scope

## 1.1 Purpose

The purpose of this document is to define how the ARM Cortex-A9 software supports the FPGA market-data processing engine.

The ARM software is responsible for source acquisition, protocol handling, event construction, memory staging, DMA scheduling, accelerator control, feed recovery, validity coordination, host interaction and diagnostics. The FPGA PL is responsible for the normalized-event hardware processing path and displayed order-book state.

The software architecture must preserve one critical boundary:

> The ARM understands the external transport and ITCH feed. The FPGA receives only the project's normalized event contract.

The FPGA must not be required to parse Ethernet, IP, UDP, MoldUDP64 or variable-length ITCH messages in the initial architecture.

## 1.2 Scope

This document covers:

- Functional-test input from an Ubuntu PC over Ethernet TCP.
- Later live-feed input over UDP multicast with MoldUDP64 sequencing and Nasdaq TotalView-ITCH 5.0 parsing.
- Feed-wide sequence validation before selected-instrument filtering.
- Instrument directory and event routing.
- Conversion to the 465-bit normalized event and canonical 59-byte image.
- DDR3 staging, DMA scheduling and buffer ownership.
- AXI4-Lite accelerator control and status collection.
- Progress/report handling and host result comparison.
- Recovery, reset, shutdown and operating-mode transitions.
- Software diagnostics and performance measurement.

The FPGA's internal order-book data structures, AXI memory-master microarchitecture and register-level ABI are defined in their respective hardware/interface documents.

## 1.3 Non-goals

The ARM software is not an exchange matching engine, order-entry gateway or trading application. It does not generate customer orders or execute trades.

The initial software does not claim production-feed entitlement, exchange-grade recovery, real-time latency guarantees or production reliability.

---

# 2. System Responsibilities and Ownership

## 2.1 Processing split

| Responsibility | ARM PS software | FPGA PL |
|---|---|---|
| PC TCP test-vector reception | Owns | — |
| Test-container validation | Owns | Validates each normalized event frame |
| UDP multicast reception | Owns in live-feed phase | — |
| MoldUDP64 session and feed-wide sequencing | Owns | — |
| ITCH parsing and message-type routing | Owns | — |
| Stock Locate directory and instrument filtering | Owns | — |
| Normalized event construction and serialization | Owns | Checks event framing and field validity |
| DDR staging and buffer scheduling | Owns | Reads/writes records through its memory master |
| MM2S DMA channel control | Owns/control | Produces the normalized-event stream; optional future S2MM is separately approved |
| Order-book records, hash tables and update pipeline | — | Owns |
| `FEED_VALID` | Owns | Observes/receives relevant state |
| `TEST_SOURCE_VALID` | Owns | Observes/receives relevant state |
| `BOOK_VALID` | Requests invalidation when necessary; observes state | Owns |
| Progress/status snapshots | Reads coherent PL progress, book validity and diagnostic status over AXI4-Lite | Produces ordered watermarks, book validity and error context |
| `LAST_ACCEPTED`, `LAST_PUBLISHED`, `LAST_RETIRED` | Reads and interprets | Owns and advances |
| Global operating mode and stream epoch | Coordinates | Validates active session context |
| Host logging and result comparison | Coordinates | Supplies status, counters and results |

The ownership table is normative for the software/hardware boundary. A status indicator must be written by its authoritative owner; a different component may request a transition but must not silently take ownership of the state.

## 2.2 Validity domains

The ARM maintains two distinct source-validity indicators:

- `TEST_SOURCE_VALID`: the uploaded test-vector container passed its validation checks.
- `FEED_VALID`: the live feed session and feed-wide sequence state are trusted.

The FPGA owns `BOOK_VALID`. It indicates that the displayed order book represents a trustworthy state for the current mode and stream epoch.

No trade-statistics validity domain is defined. The FPGA exposes only displayed-book validity for this project.

`INIT_DONE` means PL initialization completed. It does not prove that a live market book has been synchronized.

## 2.3 Operating modes

Only one normalized-event source is active in a stream epoch.

| Mode | Input source | Applicable source validity |
|---|---|---|
| `INITIALIZATION` | None | Neither source-validity flag is applicable |
| `FUNCTIONAL_TEST` | PC → Ethernet TCP → ARM | `TEST_SOURCE_VALID` |
| `LIVE_MARKET_DATA` | UDP multicast → ARM | `FEED_VALID` |
| `MAINTENANCE` | No normal event input | Neither source-validity flag is applicable |

A transition between modes must quiesce the previous source, account for already accepted work, establish a new internal stream-session ID and initialize or reconstruct the book before normal submission resumes.

---

# 3. Software Platform and Execution Model

## 3.1 Phase 1 platform

**Proposed first-stage environment: bare-metal software on the ARM Cortex-A9.**

The initial functional milestone is intended to validate the normalized-event transport, DMA integration, accelerator control and reference-model comparison without first implementing the complete live-feed processing stack.

Bare-metal is proposed because it reduces the number of software layers involved in early PS–PL bring-up and allows direct study of peripheral initialization, DMA control, interrupts and buffer ownership.

The Phase 1 functional-test path still uses Ethernet TCP from the PC. Therefore, a TCP/IP implementation suitable for the selected bare-metal environment is required. The exact network-stack package, driver version, API and integration configuration are **open decisions**.

## 3.2 Later live-feed platform

The final operating environment for the live-feed stage is **not selected by this document**.

Two candidate approaches remain:

| Candidate | Potential advantages | Costs / questions to resolve |
|---|---|---|
| Bare-metal with a suitable network stack | Small runtime, direct control, continuity with Phase 1 | Network-stack integration, memory pressure, recovery buffering, diagnostics and application complexity |
| Embedded Linux | Mature socket APIs, process model, file/logging support and easier host/application integration | Boot and driver configuration, scheduling behaviour, DMA driver/buffer integration, cache/coherency details and end-to-end latency |

The choice must be made using measurable requirements: receive rate and burst size, packet-loss behaviour, recovery-buffer capacity, DMA throughput, memory consumption, operational observability and software-development complexity.

The project should keep the feed parser, event mapper, staging manager and accelerator-control interfaces independent of the chosen runtime wherever practical. This reduces the cost of moving between bare-metal and Linux.

## 3.3 Execution model

**Proposed Phase 1 execution model:**

- One foreground control/application loop performs mode transitions, test-file validation, event scheduling, status collection and result comparison.
- Interrupt handlers perform only bounded, time-critical acknowledgement and state capture.
- Longer work—parsing, recovery decisions, reporting and logging—runs in foreground processing routines rather than inside interrupt context.
- DMA completion, accelerator interrupts and network receive notifications are converted into software-visible work items.
- Software never waits indefinitely for an interrupt, DMA completion or PL status transition; each wait has a timeout and a diagnostic failure path.

The exact use of one or both Cortex-A9 cores is open. The first implementation should avoid introducing inter-core shared-state complexity unless measurements demonstrate a need for parallel execution. Core affinity, locking and cache-sharing rules must be specified if both cores are used.

No RTOS is selected for Phase 1. An RTOS may be evaluated later if independently scheduled network, recovery, DMA and monitoring workloads require it.

---

# 4. Logical Software Architecture

## 4.1 Software components

| Component | Main responsibility | Primary inputs | Primary outputs |
|---|---|---|---|
| Platform initialization | Initialize PS clocks, MIO, DDR, required peripherals and runtime | Boot configuration | Ready platform services |
| Mode manager | Own `ACTIVE_MODE`, source selection and stream-epoch lifecycle | Host command, recovery/reset state | Mode and transition requests |
| Test receiver | Receive PC test-vector data over TCP | TCP byte stream | Candidate test container |
| Test validator | Validate test-container framing and content before source validity | Candidate container | Validated normalized test events |
| UDP receiver | Receive multicast datagrams and account for receive-buffer pressure | UDP datagrams | Datagram queue |
| MoldUDP64 processor | Validate packet framing, session, sequence and message-block boundaries | Datagram queue | Ordered ITCH message stream |
| Sequence/recovery manager | Detect gap, duplicate and out-of-order arrival; coordinate retransmission and snapshot recovery | MoldUDP64 messages and provider configuration | Contiguous feed message stream or recovery state |
| ITCH parser | Validate message type, size, field encoding and message-specific constraints | Ordered ITCH message | Parsed message record |
| Message-type router | Route book-changing, recognized non-book, system and instrument-state messages correctly | Parsed ITCH message | Typed message action |
| Instrument directory | Maintain current-day Stock Locate mapping | Stock Directory and configuration events | Stock Locate-to-symbol mapping |
| Instrument filter | Select the configured instrument after feed-wide sequence accounting | Parsed/routed message | Selected-instrument messages |
| Event mapper | Translate supported ITCH semantics into project event semantics | Selected ITCH message | Normalized logical event |
| Event serializer | Pack the fixed-width fields and produce the canonical 59-byte MSB-first image | Field-width-valid normalized logical event | Serialized event bytes |
| Normalized-event semantic validator | Enforce the six-operation book-only profile and event-specific field rules before staging/acceptance | Candidate normalized event | Accepted event or explicit validation error |
| Staging manager | Allocate, populate and reclaim DDR event slots | Serialized events | DMA-ready buffers |
| DMA manager | Configure MM2S, submit batches and track ownership/completion; optional future S2MM status export is separate | DMA-ready event buffers | DMA transfer status |
| PL control/status service | Configure the accelerator, handle status/interrupts and take coherent snapshots | Host/mode-manager requests | PL control operations and status |
| Status-snapshot service | Capture/read/release coherent progress and diagnostic snapshots | PL AXI4-Lite status/snapshot bank | Software progress and diagnostic state |
| Recovery coordinator | Coordinate source recovery, PL invalidation, replay and rebuild | Fault/event notifications | Recovery sequence |
| Diagnostics/performance monitor | Capture counters, timing, occupancy and errors | Software/PL telemetry | Logs and benchmark records |
| Host result interface | Return results and diagnostics for Python comparison | Book summary/status/report data | Test results to PC |

There is no trade-statistics, ledger or broken-trade processing path in this project. Only the six normalized book operations are submitted to the FPGA.

## 4.2 Component layering

The software is organized into four conceptual layers:

1. **Platform layer:** startup, clocks, DDR, Ethernet, DMA and low-level register/interrupt access.
2. **Transport and feed layer:** TCP test upload, UDP multicast, MoldUDP64, ITCH parsing and recovery.
3. **Market-data application layer:** instrument directory, filtering, semantic mapping, normalization and event serialization.
4. **Accelerator service layer:** staging, DMA, PL control/status, reports, diagnostics and host integration.

The parser and event-mapping logic should not directly manipulate DMA registers. Similarly, the DMA driver should not interpret ITCH message semantics.

The low-level `pack_event_payload()` and `serialize_event()` functions enforce field presence, integer type and bit-width constraints, then preserve the exact 465-bit/59-byte ABI layout. They intentionally accept arbitrary in-range bit patterns for GV bit-layout testing. They are not semantic acceptance gates. The ARM event-mapping/validation path must apply the active six-operation rules before an event is staged or submitted. The Python verification helper `validate_and_serialize_event()` models that combined boundary by applying `validate_normalized_event()` before calling the low-level serializer. Unsupported normalized event codes and non-zero reserved fields must therefore be rejected before DMA submission, even though the low-level packing primitive can encode arbitrary in-range test patterns.

## 4.3 Interfaces between modules

| Interface | Contract |
|---|---|
| Test receiver → validator | Bounded byte stream with explicit framing and end-of-transfer indication |
| UDP receiver → Mold processor | Datagram payload plus receive metadata; no assumed sequence order |
| Mold processor → sequence manager | Parsed downstream packet header and validated message-block boundaries |
| Sequence manager → ITCH parser | Complete, contiguous ITCH messages in feed order |
| ITCH parser → router/directory/filter | Parsed message type and validated fields |
| Mapper → semantic validator | One candidate project normalized-event object |
| Semantic validator → serializer | One validated six-operation book-event object |
| Serializer → staging manager | Exactly 59 canonical bytes per event |
| Staging manager → DMA manager | Buffer address, byte count, slot count and ownership token |
| DMA manager → PL | Versioned AXI4-Stream framing specified by the protocol |
| PL status service → application | Coherent status snapshot, error context and progress watermarks |
| Application → host | Book snapshot, status and test comparison result |

Exact C structure definitions, buffer descriptors, register offsets, interrupt IDs and ABI field widths belong in the ARM–FPGA interface specification, not in this logical architecture.

---

# 5. Functional-Test Software Path

## 5.1 Upload and validation

The Ubuntu PC runs the Python test generator and independent reference model. It transfers the test-vector container to the ARM test application over Ethernet TCP.

The ARM validates the entire container before setting `TEST_SOURCE_VALID` and submitting its events. Validation must include, at minimum:

- Container identifier/header semantics (to be defined) and supported version.
- Declared event count.
- Declared payload length and consistency with the event count.
- Declared integrity field(s), with algorithm and coverage defined by the eventual container format.
- Event-record length and canonical serialization validity.
- Unsupported event types or field combinations for the selected test profile.

The exact test-container header, checksum algorithm, byte order, chunk framing, retransmission policy and end-of-file handshake remain open items. TCP reliability does not replace application-level validation.

A malformed, truncated or integrity-failing container must not be partially treated as a valid test source. The ARM must reject it, record the reason and keep `TEST_SOURCE_VALID=0`.

## 5.2 Test execution

After validation:

1. The mode manager confirms `FUNCTIONAL_TEST` is active and no live source is enabled.
2. The ARM assigns a new internal stream-session ID.
3. The accelerator is initialized and reports `INIT_DONE`.
4. The test starting-state rule is established. The first functional milestone normally starts from an initialized empty book.
5. The staging manager writes canonical event images into DDR3 staging slots.
6. The DMA manager submits a batch to MM2S.
7. The PL framing adapter produces the two-beat event frame for each event.
8. The PL processes the events and exposes status/progress.
9. The ARM collects displayed-book summaries, ordered progress watermarks and diagnostic status.
10. The host result interface compares the observed state with the Python reference model.

`TEST_SOURCE_VALID` indicates that the uploaded source passed its validation checks. It does not mean every test event has been accepted or retired by the FPGA.

## 5.3 Reference-model comparison

The Python reference model is the independent behavioural oracle for functional tests. The test harness should retain the expected result for each relevant checkpoint.

Comparison should include:

- Active order count and per-order state.
- Active price levels and aggregate quantities.
- FIFO order at each price level.
- Best bid and best ask.
- Spread and selected depth.
- Event error/rejection behaviour.
- Progress-watermark consistency.

The host must compare values associated with a coherent PL snapshot or a defined progress watermark. It must not combine book fields sampled from different logical versions.

---

# 6. Live Market-Data Software Path

## 6.1 Receive and sequence the complete feed

The ARM receives UDP multicast datagrams. It validates the MoldUDP64 packet header, session identifier, message count and each length-prefixed message block.

Sequence management applies to the **complete feed**, before selected-instrument filtering. Messages belonging to other instruments still participate in feed sequence continuity.

The sequence manager must distinguish:

- Expected in-sequence messages.
- Duplicates that must not be applied twice.
- Later messages received while an earlier sequence range is missing.
- Session transitions.
- Heartbeat and end-of-session messages.
- Malformed packets and invalid message-block lengths.

The FPGA receives only selected-instrument normalized events. Therefore, feed-sequence values carried by consecutive PL events may legitimately contain gaps because messages for other instruments were filtered out. The PL must preserve input-event order and must not infer feed loss from non-consecutive source sequence values.

## 6.2 Gap, duplicate and out-of-order handling

When a feed gap is detected:

1. The ARM clears `FEED_VALID`.
2. It requests the PL to invalidate the live displayed book through the control interface; the PL remains the owner that clears `BOOK_VALID`.
3. It stops forwarding later selected-instrument events to the PL.
4. It retains later received messages in a bounded recovery/reorder buffer.
5. It requests the missing sequence range from the configured re-request service when available.
6. It validates recovered session, range, framing and order.
7. It applies missing messages exactly once and in order.
8. It reconciles the buffered later messages.
9. It resumes normalized-event submission only when continuity and the PL catch-up/rebuild conditions have been met.

If recovery fails, the ARM must coordinate trusted snapshot/reconstruction according to the feed-specific service. Recovery-buffer overflow is a continuity failure, not a condition that can be hidden by dropping messages.

The provider-specific multicast groups, re-request endpoint, retention window, snapshot transport, entitlement and operational limits are not defined by this project document.

## 6.3 ITCH parsing and message-type routing

The ITCH parser must validate the message type and the exact message length before reading fields. Integer fields are converted from their feed-defined network byte order; alpha fields are not assumed to be null-terminated strings.

The router must distinguish messages that create normalized book events from messages that update ARM-owned feed or instrument state.

| ITCH message | ARM-side handling |
|---|---|
| `A` / `F` | Validate and map to normalized `ADD` for the selected instrument |
| `X` | Map to normalized `CANCEL` |
| `D` | Map to normalized `DELETE` |
| `E` | Map to normalized `EXECUTE` using order reference and executed shares; discard Match Number after source validation |
| `C` | Map to normalized `EXECUTE_WITH_PRICE` using order reference and executed shares; discard execution price, Match Number and Printable metadata after source validation |
| `U` | Map to normalized `REPLACE`; do not relabel as generic `MODIFY` |
| `P` | Validate framing/length and consume the feed sequence position; skip without normalized event |
| `Q` | Recognize and sequence; do not forward as an ordinary displayed-book event in the initial scope |
| `B` | Validate framing/length and consume the feed sequence position; skip without normalized event or ledger lookup |
| `S` | Process as feed/session lifecycle state, not an ordinary instrument book event |
| `R` | Update/validate the current-day Stock Locate directory |
| `H` | Process instrument trading-state information; do not treat as a normal order-book update |

Exact field and message semantics remain owned by `market_data_protocol.md`.

## 6.4 Instrument directory and filtering

The ARM maintains the current-day mapping between feed-provided Stock Locate values and instrument identifiers/symbols. Directory validity and lifecycle must be tied to the appropriate feed/trading day.

Instrument filtering occurs only after feed-wide sequence accounting and message-type validation. An instrument change is a controlled mode/configuration transition; it must not silently reuse the previous book or directory state.

## 6.5 Event mapping and serialization

The event mapper converts validated selected-instrument ITCH messages into the project's normalized event contract.

The current contract defines:

- Exactly six supported normalized book event types: `ADD`, `EXECUTE`, `EXECUTE_WITH_PRICE`, `CANCEL`, `DELETE` and `REPLACE`.
- A 465-bit logical event payload.
- A canonical 59-byte MSB-first serialized image containing the 465 logical bits and seven zero padding bits.
- A 256-bit AXI4-Stream transfer using two beats per event.
- A 32-bit normalized `Quantity`; the PL zero-extends it into 64-bit internal quantity fields.

The serializer must be shared by the functional-test and live-feed paths. The two modes must not implement different byte layouts for the same logical event.

The internal `STREAM_SESSION_ID` identifies the project's processing epoch. It is not the MoldUDP64 session identifier. The source feed sequence number is retained as metadata, but the FPGA event tag and acceptance order define the local processing order.

---

# 7. DDR3 Staging, DMA and Buffer Ownership

## 7.1 DDR3 software-visible regions

The proposed shared DDR3 usage includes:

| Region | Primary owner | Purpose |
|---|---|---|
| Test/live event staging | ARM while preparing; MM2S DMA while transferring | Canonical normalized events in aligned staging slots |
| Order-record pool | PL | Fixed-size order records |
| Price-level-record pool | PL | Fixed-size price-level records |
| Recovery buffer | ARM | Bounded retention of later feed messages during recovery |

Base addresses, sizes, alignment, cache policy and access permissions are implementation/interface parameters. The ARM must not allocate buffers that overlap PL record pools or other reserved regions.

## 7.2 Canonical event versus staging slot

The 59-byte canonical image is the normalized-event protocol representation. A 64-byte slot is a proposed DMA-friendly DDR allocation containing the canonical image plus five zero slot-padding bytes.

The additional five bytes are not part of the normalized event. They are removed/ignored by the PL framing adapter. Exact adapter behaviour and DMA width conversion must be verified in Vivado.

A batch of slots is a DMA transfer unit; it is not necessarily one event frame. Per-event `TKEEP` and `TLAST` must be reconstructed from the slot/event boundaries, not inferred solely from the DMA batch boundary.

## 7.3 Buffer lifecycle

The staging manager uses explicit buffer ownership. A logical buffer transitions through states such as:

`FREE → CPU_PREPARING → READY_FOR_DMA → DMA_OWNED → DMA_COMPLETE → RECLAIMABLE → FREE`.

The actual descriptor representation may vary by DMA mode, but these rules are mandatory:

- CPU software must not modify a buffer while DMA owns it.
- DMA must not read a buffer before software has finished preparing it.
- The CPU must not reclaim a buffer before the DMA channel has completed or safely terminated the transfer.
- Transfer completion does not prove that every corresponding FPGA event has retired.
- Event completion is tracked independently through `LAST_ACCEPTED`, `LAST_PUBLISHED` and `LAST_RETIRED`.

The MM2S source buffer can be reclaimed when the DMA no longer reads it and the transfer is safely complete; it does not have to remain allocated until the PL retires the events. The software must keep event/progress accounting separately.

## 7.4 Cache coherency

The actual cache-maintenance requirements depend on the selected PS–PL memory path and software platform.

If the implementation uses a non-coherent HP path, software must clean/flush CPU-written event buffers before MM2S reads them. If optional future S2MM status export is approved, DMA-written status buffers must be invalidated before the CPU reads them. The exact APIs, memory attributes and barrier requirements must be taken from the selected bare-metal BSP or Linux DMA framework.

Do not assume cache coherency merely because the PS and PL share DDR3. The chosen topology and cache policy must be tested with patterns that expose stale cache lines and partial-line ownership errors.

## 7.5 DMA submission policy

The proposed first integration uses AXI DMA Simple/Direct Register mode. Scatter-gather may be evaluated after the basic path is verified and software submission overhead is measured.

The DMA manager must track, per submitted transfer:

- Source/destination buffer identity.
- Address and transfer length.
- Active stream-session ID.
- Event range or slot count covered by the transfer.
- Channel state and interrupt/error status.
- Buffer ownership transition.
- Whether the transfer was completed, aborted or requires recovery.

DMA MM2S transfers normalized events from DDR3 to PL. DMA S2MM is not required by the current baseline. Progress, error and coherent book-status information are initially exposed through the control/status path; any bulk output transport needs a separate approved requirement.

---

# 8. Accelerator Control, Status and Reports

## 8.1 Control path

The ARM accesses the accelerator's control/status registers through the proposed AXI4-Lite control path. The control service is the only software module that should directly manipulate the accelerator register map.

The service is responsible for:

- Reading accelerator identifier, version and capability registers.
- Configuring record-pool base addresses and capacities.
- Configuring active mode and stream-session context.
- Requesting initialization and waiting for `INIT_DONE`.
- Requesting stop/quiesce, reset and recovery actions.
- Reading validity, progress, error and performance state.
- Capturing coherent status snapshots.

The proposed register map, write-one-pulse/write-one-to-clear semantics, snapshot protocol, multiword register access and interrupt-source classes are specified in `arm_fpga_interface.md` v0.5. Absolute PS addresses, GIC IDs and final DMA IP settings remain open until integration. A bulk S2MM status-export ABI is optional future scope and is not part of the initial baseline.

## 8.2 Progress semantics

The software must interpret the PL watermarks as separate milestones:

| Watermark | Meaning | Software interpretation |
|---|---|---|
| `LAST_ACCEPTED` | Latest complete event accepted at PL ingress | Input frame entered FPGA processing |
| `LAST_PUBLISHED` | Latest contiguous complete logical update visible to eligible younger events | Book update is logically published |
| `LAST_RETIRED` | Latest contiguous event whose required book-state writes and event-specific internal completion conditions succeeded | Event processing is complete under the defined PL contract |

The ordering is evaluated within the active stream epoch and by accepted-event order/event tag. It does not require consecutive feed sequence values.

The software must not equate:
- TCP upload completion with FPGA acceptance.
- DMA MM2S completion with FPGA event retirement.
- `LAST_ACCEPTED` with a complete book update.
- `LAST_PUBLISHED` with completed DDR writeback.
- Optional future S2MM status-export completion is tracked separately and is never treated as proof of PL event retirement.

## 8.3 Coherent status collection

Related values may change while the ARM reads them. The control service should request a coherent snapshot or use an equivalent documented mechanism before collecting related multiword values.

A status sample should associate, where available:

- `ACTIVE_MODE` and `STREAM_SESSION_ID`.
- `INIT_DONE`, `BOOK_VALID`, `FEED_VALID` and `TEST_SOURCE_VALID`.
- `LAST_ACCEPTED`, `LAST_PUBLISHED`, `LAST_RETIRED`.
- Event counts, queue occupancy and high-water marks.
- Current error code and diagnostic context.
- Best bid, best ask, spread and selected depth.

The host must know which watermark/epoch a snapshot represents.

## 8.4 Interrupt policy

Interrupt handlers should be short and bounded. They may acknowledge the source, capture essential status and enqueue a software work item. They should not perform long feed recovery, file transfer, logging, parser walks or reference-model comparison.

Polling remains appropriate for stable status and initial bring-up. Interrupts are useful for DMA completion/error, significant accelerator state changes and fatal conditions. The final interrupt-versus-polling policy is a software implementation decision to be measured and documented.

---

# 9. Recovery, Reset and Mode Transitions

## 9.1 Recovery coordinator

The recovery coordinator combines ARM source status with PL book status and DMA transaction state. It must never declare the system recovered solely because a network feed has become contiguous.

A live recovery can require all of the following:

1. Feed session and sequence continuity restored.
2. Recovery buffer reconciled without duplicates or omissions.
3. FPGA accepted/published/retired positions known.
4. Book state rebuilt or replayed from a trusted point.
5. Required PL memory writes and event-specific internal completion conditions completed.
6. `BOOK_VALID` re-established by the PL.

## 9.2 Graceful reset

For a graceful reset:

1. Stop scheduling new DMA transfers.
2. Stop accepting new source events; the live receiver may continue bounded buffering.
3. Request PL quiescence.
4. Drain accepted events and outstanding AXI transactions where safe.
5. Confirm event tracker, DMA source-buffer ownership, forwarding and record-memory transaction state are accounted for; watermark equality alone is insufficient.
6. Clear book validity before destructive reinitialization.
7. Reset the required accelerator/DMA components in the defined sequence.
8. Initialize the PL structures and wait for `INIT_DONE`.
9. Assign a new internal stream-session ID.
10. Revalidate the test source or re-synchronize the live feed before resuming.

## 9.3 Emergency recovery

For an internal consistency fault, DDR response error, uncertain stream boundary or unrecoverable feed gap:

- Stop new event submissions.
- Request the PL to stop accepting and publishing unsafe work.
- Capture error context before clearing diagnostics.
- Resolve or safely terminate outstanding DMA and AXI transactions before reusing their IDs or buffers.
- Mark the affected validity domains invalid.
- Determine the last safely accepted/published/retired position.
- Rebuild/replay from a trusted source position.
- Resume only after source and book validity conditions are met.

The ARM must not blindly retransmit an entire DMA batch because some events may already have been accepted by the PL.

## 9.4 Non-book ITCH messages

The ARM recognizes, validates and sequence-accounts non-book ITCH messages
such as `P` Trade, `B` Broken Trade and `Q` Cross Trade, then skips them for
the selected displayed-order book. These source messages do not generate
normalized FPGA events. No trade-statistics engine, Match Number ledger,
trade-reversal operation or trade-contribution report path is implemented.

## 9.5 Stream-epoch protection

A new internal stream-session ID is required when the source mode changes or when reset/reconstruction makes prior event identity unsafe.

Events, DMA completions, status snapshots and any optional future status-export records must be associated with the correct stream epoch. A stale event or status-export record from an earlier epoch must be rejected rather than associated with the new book.

---

# 10. Diagnostics and Performance Measurement

## 10.1 ARM software diagnostics

The ARM should record:

- UDP datagrams and ITCH messages received.
- MoldUDP64 session changes, expected sequence, duplicates, gaps and re-requests.
- Out-of-order/recovery-buffer occupancy and overflow.
- ITCH parser errors by message type.
- Stock Locate directory errors and selected-instrument message counts.
- Normalized events generated and serialized.
- DMA transfers submitted/completed/failed and buffer high-water marks.
- AXI DMA channel errors and timeout counts.
- PL `LAST_ACCEPTED`, `LAST_PUBLISHED`, `LAST_RETIRED` snapshots.
- `FEED_VALID`, `TEST_SOURCE_VALID` and `BOOK_VALID`.
- Recovery attempts, success/failure and elapsed time.
- Order-book operation counts, lookup outcomes, rejected-event counts and invariant/capacity errors.

Error records should include timestamp, active mode, stream-session ID, feed session/sequence where relevant, event tag where available, DMA context and PL error information.

## 10.2 Performance boundaries

Measurements must separate:

1. Network receive and feed-protocol processing.
2. ITCH parsing, instrument filtering and normalization.
3. Event serialization and DDR staging.
4. DMA MM2S transfer and stream framing.
5. PL event acceptance-to-retirement performance.
6. AXI4-Lite snapshot/status readout; optional future S2MM status-export performance only if approved.
7. Host result collection and Python comparison.

The PL engine's retired-event throughput must not be reported as end-to-end live feed throughput unless the complete receive-to-retire path was measured.

The initial system targets of 1 million events/s and 100 MHz, and stretch targets of 10 million events/s and 200 MHz, remain provisional system/PL goals from the SRD. They are not assumed to be achievable by the ARM feed pipeline without separate measurement.

## 10.3 Host reporting

The PC/Python reference model is the independent correctness baseline for functional testing. The ARM reports observed results and diagnostics to the host application using the selected development interface. The exact result-container format and transport after FPGA processing are open implementation items.

---

# 11. Software Verification Strategy

The software must be verified independently before full PS–PL integration.

| Test area | Required cases |
|---|---|
| Test-container parser | Valid file, bad magic/version, wrong count/length, truncated file, integrity mismatch, unknown event type |
| Normalized-event serializer | Golden vectors for all event types, exact 465-bit to 59-byte mapping, byte order and zero padding |
| MoldUDP64 parser | Valid packets, zero-count heartbeat, end-of-session, malformed length, inconsistent count, invalid session |
| Sequence manager | In-sequence stream, gap, duplicate, out-of-order, recovery success/failure, session transition and buffer overflow |
| ITCH parser/router | Every supported message type, exact message lengths, invalid fields, Stock Locate and message-type routing |
| Instrument filter | Interleaved symbols, filtered events, directory update and selected-instrument switch |
| Event mapper | `A/F`, `X`, `D`, `E`, `C`, `U` mapping to the six normalized book operations; `P/B/Q` are sequence-accounted and skipped |
| DMA manager | Buffer ownership, alignment, cache maintenance, timeout, channel error, partial transfer and reset |
| PL control service | Version/capability check, initialization, mode, coherent snapshot, validity and reset handshakes |
| Recovery coordinator | Feed gap, PL fault, DMA error, reset during transfer, stale epoch and safe replay boundary |
| End-to-end | Compare FPGA result snapshots to Python reference at known event checkpoints |

The software and SystemVerilog implementation must share golden serialized event vectors. The independent Python model must not reuse the RTL's update logic as its only correctness oracle.

---

## 11.1 Verification Responsibilities

The software components are verified through the `SW-*`, `DMA-*`, `IF-*`, `SYS-*` and later `FEED-*` test groups in `../verification/verification_plan.md` v0.21. In particular, tests must cover complete test-container validation, source-validity ownership, staging-slot serialization, cache maintenance, DMA buffer ownership, bounded waits, progress snapshots and recovery decisions. A software test is not considered passed solely because a DMA interrupt occurred; the submitted event range must be reconciled with FPGA acceptance/publication/retirement progress.

# 12. Open Decisions

| ID | Open decision | Required evidence / owning activity |
|---|---|---|
| SW-01 | Bare-metal TCP/IP stack and Ethernet driver for Phase 1 test upload | Board BSP support, memory use, TCP integrity and sustained transfer tests |
| SW-02 | Bare-metal versus embedded Linux for live-feed operation | Receive rate/burst, recovery, DMA integration, latency and operational comparison |
| SW-03 | Exact CPU core allocation and whether an RTOS is needed | Profile CPU load, concurrency and shared-state complexity |
| SW-04 | Test-container header, versioning, framing, checksum and acknowledgement | Define and test PC-to-ARM application protocol |
| SW-05 | UDP socket/raw-driver receive path and multicast configuration | Verify board Ethernet PHY/MAC path and selected software runtime |
| SW-06 | MoldUDP64 re-request endpoint, retention, timeout and rate limits | Confirm actual feed-provider service documentation |
| SW-07 | Recovery buffer capacity and overflow policy | Derive from feed burst, gap duration, re-request latency and available DDR |
| SW-08 | Snapshot service, format, entitlement and sequence cutover | Confirm actual feed-provider implementation |
| SW-09 | Exact DMA driver/API and Simple mode configuration | Vivado design, selected software platform and DMA test |
| SW-10 | Cache maintenance and DDR region attributes | Verify actual HP/ACP topology and memory mappings |
| SW-11 | Proposed PL register map and snapshot handshake defined; absolute addresses, exact register constants and interrupt IDs remain to be frozen | `arm_fpga_interface.md` v0.5 / Vivado integration |
| SW-12 | PL progress/status return path | Define and verify ordered book-progress/status transport and diagnostic ownership |
| SW-13 | Host result-return transport and test report container | Functional-test integration design |
| SW-14 | Logging destination, persistence and counter rollover policy | Runtime/observability implementation |
| SW-15 | Software watchdog and timeout policy | Fault-injection and recovery tests |

---

# 13. Implementation Sequence

The recommended implementation order is:

1. **Platform and PL access:** initialize PS/DDR, configure PL, access AXI4-Lite registers and verify status reads.
2. **DMA smoke test:** allocate aligned DDR buffers, configure MM2S and verify PL receives a known byte pattern.
3. **Normalized serializer:** implement the 465-bit logical-event to 59-byte canonical image mapping and verify golden vectors.
4. **Test-container receiver:** receive a TCP test file, validate it completely and set `TEST_SOURCE_VALID` only after success.
5. **Staging and stream adapter:** use the proposed 64-byte slots, strip slot padding and verify exact per-event `TKEEP`/`TLAST` under backpressure.
6. **PL control and progress:** implement initialization, mode/session programming, coherent status reads and watermark collection.
7. **Reference comparison:** execute deterministic test sets and compare PL book snapshots against the Python model.
8. **Error/reset tests:** exercise DMA errors, stream stalls, reset and stale epoch rejection.
9. **Live-feed extension:** add UDP receive, MoldUDP64 sequencing, ITCH parser, directory/filter and live recovery only after the functional test path is stable.


---

# References and Related Documents

Software module, DMA ownership, source validation and end-to-end functional tests are coordinated by `../verification/verification_plan.md` v0.21.

1. `system_requirements.md` v0.11 — system scope, operating modes, functional requirements, recovery and performance targets.
2. `market_data_protocol.md` v1.3 — MoldUDP64/ITCH semantics, message routing, normalized event fields and serialization.
3. `hardware_architecture.md` v0.10 — Zynq PS/PL topology, DDR3, AXI DMA, record-memory master, clocks and reset.
4. `arm_fpga_interface.md` v0.5 — proposed register ABI, buffer ownership, snapshots, progress and interrupt semantics.
5. `data_flow.md` v0.7 — end-to-end data movement, initialization, backpressure, recovery and lifecycle.
6. `order_book_design.md` v0.7 — internal PL data structures, event processing, forwarding, publication and retirement.
7. `verification_plan.md` — planned software, RTL and system-level verification approach.

---

**End of document — Version 0.5**
