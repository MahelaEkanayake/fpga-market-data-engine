# Verification Plan

**Project:** FPGA-Accelerated Real-Time Financial Market-Data Processing Engine  
**Document:** `verification_plan.md`  
**Version:** 0.1  
**Status:** Initial verification strategy — test architecture and acceptance criteria defined; testbenches, software tests and hardware execution pending  
**Target platform:** Digilent Arty Z7-20 / Zynq-7020 (`XC7Z020-1CLG400C`)  
**Primary implementation languages:** SystemVerilog, C and Python  
**Date:** 9 December 2026  
**Aligned documents:** `system_requirements.md` v0.7; `market_data_protocol.md` v1.0; `hardware_architecture.md` v0.7; `software_architecture.md` v0.3; `data_flow.md` v0.4; `order_book_design.md` v0.4; `arm_fpga_interface.md` v0.2

---

## Document Status and Conventions

This document defines how the project will demonstrate functional correctness, interface conformance, fault handling and measured performance. It coordinates verification across protocol handling, ARM software, FPGA RTL, AXI/DDR data movement and the integrated Zynq system.

It is a verification plan, not evidence that any test has already passed. A test is considered **implemented** only when the test procedure exists and can be executed. It is considered **passed** only when the recorded run satisfies its pass criteria. A design statement, simulation screenshot or successful synthesis alone is not proof of end-to-end correctness.

The following status terms are used:

- **Planned** — test or verification activity is specified but not yet implemented.
- **Implemented** — repeatable test code/procedure exists.
- **Passed** — the test completed and all pass criteria were met for a recorded design revision.
- **Failed** — one or more pass criteria were not met.
- **Blocked** — execution depends on an unresolved tool, interface, board or external-service decision.
- **Not applicable** — explicitly outside the scope of the current milestone.

### Revision history

| Version | Description |
|---|---|
| 0.1 | Initial system verification strategy covering protocol vectors, RTL unit/block testing, AXI/DDR and DMA integration, Python reference-model comparison, software tests, board bring-up, fault injection, traceability and evidence recording. |

## Embedded diagrams

![Verification levels and evidence flow](../../diagrams/16_verification_strategy.svg)

![Verification environments and shared test vectors](../../diagrams/17_verification_environment.svg)

![Test coverage and document traceability](../../diagrams/18_test_traceability.svg)

The diagrams are planning views. They do not imply that testbenches, software harnesses, board tests or coverage results already exist.

---

# 1. Purpose and Scope

## 1.1 Purpose

The purpose of this plan is to define a repeatable path from individual protocol and data-structure checks to an integrated ARM–FPGA demonstration on the Arty Z7-20.

The verification process must answer four questions:

1. Does each input representation obey its defined protocol and framing contract?
2. Does the FPGA apply each accepted normalized event to the displayed book correctly and preserve the required ordering/invariants?
3. Do the ARM, DMA, AXI interfaces and FPGA cooperate without losing, duplicating, corrupting or mis-accounting events?
4. Are measured performance and resource results supported by reproducible test conditions and implementation reports?

## 1.2 In Scope

This plan covers:

- 465-bit normalized-event payload construction and the 59-byte canonical image.
- 256-bit AXI4-Stream two-beat event framing and the proposed 64-byte DDR staging-slot adapter.
- ARM-side functional-test application, source validation, staging, DMA control and accelerator control/status services.
- AXI4-Lite register behaviour and the proposed ARM–FPGA ABI.
- AXI DMA MM2S input transfer and the later S2MM report path when implemented.
- DDR3 record access, BRAM hash bucket tables, order/price-level structures and event processing.
- Book operations: `ADD`, `CANCEL`, `DELETE`, `EXECUTE`, `EXECUTE_WITH_PRICE` and `REPLACE`.
- Event acceptance, resource reservation, forwarding, publication, retirement, watermarks and backpressure.
- Reset, recovery, invalidation, stale-session rejection and independent validity domains.
- Later live-feed processing: UDP multicast, MoldUDP64 sequence handling, ITCH parsing, directory updates, instrument filtering and recovery.
- Simulation, software-host, integration and on-board verification.
- Performance measurement and evidence capture.

## 1.3 Out of Scope for Initial Acceptance

The initial book-only milestone does not require:

- Production exchange connectivity or feed entitlements.
- Proof of exchange-grade recovery or production reliability.
- The later `TRADE` / `TRADE_REVERSAL` statistics path and final S2MM report ABI.
- Multiple instruments or multiple independent order books.
- Demonstration of the 4,096-order stretch capacity.
- A worst-case latency guarantee unless a separate bounded-analysis method is completed.

The live-feed stage is a later acceptance layer. Functional correctness of the book engine can be established first using deterministic normalized test vectors.

## 1.4 Authority and Boundaries

The verification plan does not redefine source behaviour. The authoritative documents remain:

| Concern | Authority |
|---|---|
| System scope and externally visible requirements | `../requirements/system_requirements.md` |
| ITCH/MoldUDP64 semantics and normalized-event wire contract | `../protocol/market_data_protocol.md` |
| PS/PL topology, AXI, DMA, clocks, reset and physical memory paths | `../architecture/hardware_architecture.md` |
| ARM modules, runtime proposals, feed software and DMA/buffer ownership | `../architecture/software_architecture.md` |
| End-to-end lifecycle, operating modes, backpressure and recovery flow | `../architecture/data_flow.md` |
| Internal records, hash/list structures, event semantics and PL invariants | `../architecture/order_book_design.md` |
| Software-visible register ABI, commands, snapshots and status semantics | `../architecture/arm_fpga_interface.md` |

A discrepancy found during verification must be recorded and resolved in the owning document before silently changing the test oracle.

---

# 2. Verification Strategy

## 2.1 Layered Verification

Verification proceeds from small, deterministic components toward the complete system. A later level depends on the earlier level passing for the same design revision.

| Level | Scope | Primary evidence | Exit condition |
|---|---|---|---|
| V0 — Contract/static review | Requirements, field tables, register map, document cross-references and golden-vector definitions | Review checklist, schema/consistency checks | No unresolved contradiction affecting the test oracle; open items labelled |
| V1 — Unit verification | Hash functions, pointer checks, free lists, queues, lists, arithmetic, serializer and parser functions | Unit test logs and directed vectors | Unit tests pass and local invariants hold |
| V2 — RTL block/interface verification | AXI4-Lite register bank, stream adapter, DDR record master, event tracker and forwarding structures | Self-checking SystemVerilog testbench, assertions and waveforms | Protocol/handshake behaviour passes block-level tests |
| V3 — Subsystem verification | Complete order-book engine, DMA path and ARM software services | Scoreboards, memory model, software logs and reference comparisons | All six book operations pass and state remains consistent |
| V4 — System simulation/integration | ARM-to-PL lifecycle, source modes, DMA batches, error/recovery and reset | Integrated simulation or co-simulation logs and captured status | No loss/duplication/reordering; progress/validity lifecycle passes |
| V5 — Board verification | Vivado implementation on Arty Z7-20, PS software, DDR and actual DMA/interrupt paths | Bitstream/build reports, serial logs, test results and hardware measurements | Board-level acceptance tests pass for the demonstrated configuration |

A level may be partially applicable when a dependency is not yet implemented. The report must state `BLOCKED` or `NOT APPLICABLE`; it must not be reported as passed.

## 2.2 Verification Principles

1. **Independent oracle:** the Python reference model must implement the protocol semantics independently of the RTL data structures and update implementation.
2. **Shared event vectors:** Python serialization, C/ARM decoding and SystemVerilog testbench logic must use common, versioned golden vectors for the canonical event image and stream framing.
3. **Check at retirement:** order-book state comparisons are made after the corresponding event has retired, or at an explicitly defined stable checkpoint. Input acceptance or DMA completion is not a substitute for event completion.
4. **Deterministic first, randomized second:** every randomized failure must be reproducible from the recorded seed and exact event sequence. Directed edge cases remain mandatory.
5. **Fault injection:** memory delays, channel stalls, malformed frames, invalid events, reset requests and selected AXI error responses must be introduced deliberately.
6. **No silent loss:** all submitted event ranges must be accounted for as accepted, not accepted, rejected, retired or explicitly invalidated/replayed.
7. **Separate validity:** `TEST_SOURCE_VALID`, `FEED_VALID`, `BOOK_VALID` and `TRADE_STATS_VALID` are checked according to their distinct owners and meanings.
8. **Evidence over claims:** synthesis, timing, resource and performance results are recorded from the actual build and test environment.

## 2.3 Verification Pass/Fail Rules

A test passes only when all of its stated expected results and assertions hold. A test fails when there is any unexplained state mismatch, protocol violation, dropped/duplicated/reordered accepted event, unexpected validity transition, unaccounted AXI transaction, memory corruption or unmet timeout.

A known, documented limitation may block a later-stage test. It does not convert an incomplete test into a pass. Waivers must identify the scope, rationale, owner and affected requirement/test IDs.

---

# 3. Verification Environment

## 3.1 Host-Side Python Environment

The host test environment provides:

- Normalized-event vector generation.
- Canonical 59-byte serialization and expected AXI beat construction.
- An independent order-book reference model.
- Deterministic and randomized event-sequence generation.
- Test-container generation for the PC-to-ARM functional path once its format is frozen.
- Comparison of FPGA/ARM-observed state against expected results.
- Test-run metadata and report generation.

The reference model should use clear software-native structures (for example, dictionaries and ordered collections). It should not copy the RTL's XOR-fold hash, linked-list or forwarding-buffer implementation as its only oracle; otherwise the same design defect could exist in both implementations.

## 3.2 SystemVerilog Simulation Environment

The RTL environment should provide:

- Self-checking testbenches for each unit and integrated block.
- AXI4-Stream source/sink agents capable of applying randomized `TREADY` stalls.
- AXI4-Lite register read/write stimulus and checking.
- A DDR/AXI memory model with programmable wait states, legal response behaviour, transaction tracking and controlled error injection.
- Scoreboards for event acceptance, publication, retirement and record contents.
- Assertions/checkers for protocol and structural invariants.
- A mechanism to load the same golden event vectors used by the Python test environment.

The specific simulator, AXI VIP/BFM product and coverage tooling are not frozen by this plan. The project may use vendor VIP or project-owned SystemVerilog BFMs; whichever is selected must be versioned and documented.

## 3.3 On-Board Environment

The board-level test environment comprises:

- Ubuntu PC test harness and Python reference model.
- Ethernet TCP upload to the ARM test application for the functional mode.
- ARM software for platform initialization, DDR staging, DMA management and accelerator control/status.
- AXI DMA MM2S and PL event-framing adapter.
- FPGA order-book engine and dedicated record-memory AXI master.
- Status/progress observation through the implemented AXI4-Lite ABI; S2MM reports only when that capability is implemented.

The Phase 1 software proposal is bare-metal. The precise bare-metal TCP/IP stack/driver remains an open software decision. The live-feed OS/network-stack choice is also open and is not required for the first functional board test.

## 3.4 Test Configuration Control

Each test run must record, where applicable:

- Repository commit or source revision.
- Document/interface ABI versions and event-vector version.
- FPGA part and board revision.
- Vivado version, IP versions and relevant IP customization parameters.
- Simulator and testbench/BFM versions.
- ARM software build identifier and selected runtime.
- Clock frequencies and reset configuration.
- Test ID, test name, pass/fail/blocked status and timestamp.
- Random seed and exact event-input file hash for randomized tests.
- Expected and observed result summaries.
- Logs, assertion output, waveform references and implementation reports.

A test result without enough configuration data to reproduce it is incomplete evidence.

---

# 4. Test Data, Golden Vectors and Oracles

## 4.1 Canonical Event Vectors

The protocol defines a 465-bit logical payload serialized into a 59-byte canonical image with seven zero padding bits. The AXI4-Stream representation uses two 256-bit beats per event. The proposed DDR staging arrangement uses 64-byte slots, with five slot-padding bytes beyond the 59-byte canonical image.

These are separate representations and must be verified separately:

| Representation | Expected contract | Verification focus |
|---|---|---|
| Logical normalized event | 465 defined bits with field-validity rules | Field widths, required/unused fields, event semantics |
| Canonical event image | 59 bytes, MSB-first logical serialization, seven zero pad bits | Exact byte sequence, endianness and padding |
| DDR staging slot | Proposed 64-byte slot: 59 canonical bytes + 5 zero slot-padding bytes | Slot alignment, padding and slot indexing |
| AXI4-Stream frame | 256-bit `TDATA`, two beats/event; beat 0 `TKEEP=0xFFFFFFFF`, `TLAST=0`; beat 1 `TKEEP=0x07FFFFFF`, `TLAST=1` | Byte-lane mapping, byte enables, per-event TLAST and stalls |
| DMA batch | One transfer may contain multiple complete 64-byte slots | Length, integral slot count, batch/event boundary separation |

The golden vectors must include every event type in the contract, valid and invalid field combinations, boundary values, non-zero values in different byte lanes and zero-padding checks. The vectors must be stored under version control and consumed by both software and RTL tests.

## 4.2 Python Reference Model

The Python model is the functional oracle for the displayed order book. It must independently implement:

- BUY and SELL sides.
- Active order identity, price and remaining quantity.
- Price-level aggregate quantity and active-order count.
- Feed-defined FIFO time priority within each price level.
- BUY descending and SELL ascending price ordering.
- Best bid, best ask and spread availability rules.
- The six initial book-changing operations.
- Semantic rejection and the expected validity/error outcome where specified.

For every test sequence, the model records expected state after each event or explicitly selected checkpoint. The RTL comparison point must be identified as retired-event progress, not DMA completion.

## 4.3 Comparison Boundary

The first implementation must provide a documented means to inspect enough FPGA state for comparison. That may be a test/debug readback path, host-visible snapshot registers or a simulation-only hierarchical checker. The final full-order-book export ABI is not defined by the current interface specification; until it is, tests must state which externally visible values and internal simulation structures are checked.

---

# 5. Verification Suites and Test Catalogue

Test IDs below are stable identifiers intended for traceability. Detailed vectors, exact expected values and executable procedures are maintained with the test source code as implementation is developed.

## 5.1 Protocol and Serialization Tests (`PROT`)

| Test ID | Test objective | Minimum stimuli / checks |
|---|---|---|
| PROT-001 | Logical field contract | One valid vector per event type; verify field widths, field-validity rules and unused-field zeroing |
| PROT-002 | Canonical 59-byte serializer | Check byte-for-byte output for hand-calculated golden vectors, including 64-bit IDs, sequence, timestamp and boundary prices/quantities |
| PROT-003 | Padding and reserved fields | Seven canonical pad bits and all reserved/unused fields are zero; malformed non-zero padding is rejected |
| PROT-004 | AXI4-Stream mapping | Verify lane 0 is `TDATA[7:0]`, beat 0/1 byte placement, `TKEEP` and per-event `TLAST` |
| PROT-005 | 64-byte staging adapter | Verify 59 canonical bytes plus five zero slot-padding bytes; reject non-zero slot padding and invalid lengths |
| PROT-006 | DMA batch framing | One slot, multiple slots, batch boundaries and back-to-back batches; `TLAST` remains per event, not per batch |
| PROT-007 | Stream backpressure | Random stalls on `TREADY`; source `TVALID`, `TDATA`, `TKEEP` and `TLAST` remain stable until handshake |
| PROT-008 | Event/session validation | Correct active stream-session accepted; stale or unexpected session rejected/handled as specified |

Live protocol tests are separated from normalized-event tests:

| Test ID | Test objective | Minimum stimuli / checks |
|---|---|---|
| FEED-001 | MoldUDP64 packet parser | Header lengths, message count, variable message blocks, heartbeat and end-of-session handling |
| FEED-002 | Feed-wide sequence manager | In-order messages, packet gaps, duplicate/late packets, heartbeat gap indication and session change |
| FEED-003 | ITCH message parser | Supported message lengths, big-endian fields, malformed/truncated messages and unknown message types |
| FEED-004 | Stock Locate directory | `R` messages update the mapping table; instrument-specific messages use the current mapping; missing/stale mapping is handled explicitly |
| FEED-005 | Sequencing before filtering | Messages for unselected instruments still advance feed-wide sequence; resulting selected-instrument feed-sequence values may contain gaps |
| FEED-006 | Feed recovery | Retransmission/reorder buffer, exactly-once re-entry, recovery-buffer overflow and inability-to-recover invalidation |

`FEED-*` tests belong to the later live-feed milestone and do not block the initial normalized-vector book-engine milestone.

## 5.2 RTL Unit and Data-Structure Tests (`UNIT`, `DS`)

| Test ID | Unit | Required cases |
|---|---|---|
| UNIT-001 | Pointer encoding/range | Valid indexes, NULL value 1024, reserved/out-of-range indexes, no dereference before range validation |
| UNIT-002 | Record address calculation | 32-byte alignment, base-plus-index stride, address-width overflow and pool boundary |
| UNIT-003 | Quantity arithmetic | 32-to-64-bit zero extension, addition overflow, subtraction underflow and zero-result handling |
| DS-001 | Order free list | Empty, singleton, allocate, release, exhaustion and no duplicate free membership |
| DS-002 | Price-level free list | Same cases as order free list; count/capacity consistency |
| DS-003 | Order-ID hash | XOR-fold index, empty bucket, hit/miss, collision chain insert/delete and maximum configured chain walk |
| DS-004 | Price-level hash | `(SIDE, PRICE)` key construction, collision chain, hit/miss, insert/delete and side distinction |
| DS-005 | Per-price FIFO | Append, remove head/middle/tail, singleton transitions and bidirectional link consistency |
| DS-006 | Sorted BUY/SELL lists | Head/middle/tail insertion/removal, equal-price uniqueness, descending BUY and ascending SELL order |
| DS-007 | Price-level aggregate | Aggregate quantity/order count follows each order insertion, partial reduction, removal and empty-level deletion |
| DS-008 | Record read/write assembly | 32-byte record represented by four 64-bit memory beats; field slices and byte/word order checked against record definition |

The detailed record fields and structural invariants remain owned by `order_book_design.md`. These test IDs do not freeze record layouts that are still marked provisional there.

## 5.3 Displayed-Book Event Tests (`BOOK`)

Each operation is tested from controlled starting states and compared against the Python reference model.

| Test ID | Operation | Minimum directed cases |
|---|---|---|
| BOOK-ADD | `ADD` | First order on side; existing price level; new best/middle/worst level; duplicate active ID; full record pool; valid allocation and FIFO append |
| BOOK-CANCEL | `CANCEL` | Partial reduction; exact full reduction; invalid zero/over-remaining quantity; unknown order; aggregate update; removal when remaining quantity becomes zero |
| BOOK-DELETE | `DELETE` | Remove sole order at level; head/middle/tail order; remove level when last order disappears; unknown ID |
| BOOK-EXEC | `EXECUTE` | Partial and full execution; use stored order price; update remaining quantity and price-level aggregate; trade contribution eligibility handled per protocol |
| BOOK-EXECPRICE | `EXECUTE_WITH_PRICE` | Printable `Y` and `N`; displayed-book update in both cases; trade-statistics eligibility differs according to flag |
| BOOK-REPLACE | `REPLACE` | Same-price replacement; new price; old level becomes empty; new level insertion; identifier change; resource-pool capacity boundary and same-event level reuse if implemented |
| BOOK-SEQ | Event sequence | Mixed valid event sequence, consecutive operations on same order/level, and repeated best-price changes |
| BOOK-INVALID | Invalid semantic event | Duplicate ID, unknown order, quantity underflow, invalid type/side/reserved bit; no partial publication |

Initial milestone acceptance requires the six book operations. `TRADE` and `TRADE_REVERSAL` are tested only when the later trade-statistics subsystem and report contract are implemented.

## 5.4 AXI, DDR and Memory Tests (`MEM`, `AXI`)

| Test ID | Test objective | Minimum stimuli / checks |
|---|---|---|
| MEM-001 | DDR record-pool boundaries | Lowest/highest record indexes, alignment, pool-range bounds and no overlap between programmed pools |
| MEM-002 | DDR read/write data integrity | Address-dependent data patterns, walking bits, all-zero/all-one and alternating patterns across all four 64-bit beats |
| AXI-001 | AXI read channel | Address/data stalls, legal bursts, configured outstanding limit, response association and error response handling |
| AXI-002 | AXI write channel | Independent AW/W channel stalls, response association, write errors and write completion accounting |
| AXI-003 | Read/write concurrency | Concurrent read and write traffic within configured outstanding limits; arbitration and no starvation within defined policy |
| AXI-004 | Transaction ID accounting | Each issued transaction has one live context; each response retires exactly one context; no ID reuse while outstanding |
| AXI-005 | Same-record ordering | Write-after-write ordering and read-after-write forwarding prevent stale record consumption |
| AXI-006 | Initialization completion | `INIT_DONE` is not asserted before all required initialization writes succeed |
| AXI-007 | Memory fault/reset | Inject selected read/write errors and reset/fault with outstanding transactions; resolve/account before reusing IDs or buffers |

The memory model may randomize wait states and legal response timing. It must obey the AXI rules and the design's configured transaction-ID/order assumptions; it must not create illegal response behaviour merely to force a failure.

## 5.5 Pipeline, Forwarding and Ordering Tests (`PIPE`)

| Test ID | Test objective | Minimum stimuli / checks |
|---|---|---|
| PIPE-001 | Multiple events in flight | Independent events overlap while externally visible publication/retirement remain in acceptance order |
| PIPE-002 | Same-order dependencies | Several older/younger events update one order; each reads newest eligible published/forwarded version |
| PIPE-003 | Same-level dependencies | Multiple events update one price-level aggregate and queue endpoints |
| PIPE-004 | Bucket forwarding | Same bucket receives consecutive insert/delete operations; lookup sees correct bucket-head/chain state |
| PIPE-005 | Cross-structure publication | Order, price-level, hash bucket, FIFO, sorted list and global metadata become visible as one complete event transition |
| PIPE-006 | Reservation ordering | Central reservation is all-or-none and in acceptance order; no younger bypass in initial design |
| PIPE-007 | Forwarding-buffer pressure | Buffer-full condition stalls safely; no valid entry overwritten or released prematurely |
| PIPE-008 | Out-of-order memory completion | Permitted response timing variation does not allow out-of-order publication or retirement |
| PIPE-009 | Fatal fault with younger work | Stop acceptance/publication, clear book validity and account for all accepted and outstanding work according to recovery policy |
| PIPE-010 | Event tag and epoch | Monotonic watermarks, age comparison, tag wrap/drain and new stream-session epoch rules |

The detailed forwarding algorithms and event state-transition rules are owned by `order_book_design.md`.

## 5.6 AXI4-Lite and ARM–FPGA Interface Tests (`IF`)

| Test ID | Test objective | Minimum stimuli / checks |
|---|---|---|
| IF-001 | Identity/capability | Read device ID, ABI version, hardware revision and capability; unsupported major ABI rejected by software |
| IF-002 | Access semantics | RO/RW/WO/W1P/W1C behaviour, reserved bits read zero and invalid writes handled as specified |
| IF-003 | Configuration validation | Base alignment, capacities, pool ranges, overlap, supported mode and apply only in safe state |
| IF-004 | Command state machine | Init, apply, quiesce, resume, invalidate and graceful reset; illegal-state commands rejected and recorded |
| IF-005 | Quiesce versus drain | Quiesce with partial frame/in-flight work; `DRAINED` only after event, AXI and required-report obligations complete |
| IF-006 | Coherent snapshots | Capture/release, stable multiword fields, snapshot ID and no torn progress values |
| IF-007 | Progress identity | Session ID + event tag + source feed sequence context; acceptance, publication and retirement are distinct |
| IF-008 | Interrupts | Sticky sources, masks, acknowledgements, simultaneous sources and DMA IRQ separation |
| IF-009 | Error capture | First-error context, error acknowledgement and no implicit restoration of `BOOK_VALID` |
| IF-010 | Timeout/recovery | Every software wait bounded; timeout captures diagnostics and enters documented recovery path |

The register map is currently a proposed ABI. These tests become executable against RTL once the register bank and shared software/RTL definitions are instantiated.

## 5.7 DMA and Software Tests (`DMA`, `SW`)

| Test ID | Test objective | Minimum stimuli / checks |
|---|---|---|
| DMA-001 | MM2S known-pattern smoke test | Prepare aligned DDR buffer; transfer fixed test pattern; verify PL observes exact bytes |
| DMA-002 | Multi-slot batch | Transfer one and multiple 64-byte slots; adapter emits exactly two event beats per slot |
| DMA-003 | Buffer ownership | CPU prepare → cache clean/barrier → DMA-owned → completion/recovery → reclaim; no CPU mutation while DMA owns buffer |
| DMA-004 | Cache visibility | Patterns that expose stale cache lines; alignment and cache-line boundary cases using actual configured memory attributes |
| DMA-005 | DMA error/partial transfer | Halt/reset and recover according to selected IP/driver; determine accepted event boundary; do not blindly replay a full ambiguous batch |
| SW-001 | Test-container validation | Valid, unsupported-version, malformed, truncated, count/length mismatch and integrity-failing file; no partial source-valid state |
| SW-002 | Test-source state | `TEST_SOURCE_VALID` asserts only after complete validation and is distinct from FPGA book validity |
| SW-003 | Register service | Probe, configure, init, snapshot, quiesce, drain, resume and invalidate using shared ABI definitions |
| SW-004 | Transfer accounting | Every DMA batch mapped to event range, transfer ID, completion status and observed FPGA progress |
| SW-005 | Result comparison | Compare FPGA outputs/state against Python oracle at retired-event checkpoints; save reproducible mismatch context |
| SW-006 | Timeout and diagnostic path | Inject delayed/missing completion and verify bounded timeout, status snapshot and error log |

S2MM-specific tests are added when the report stream and record ABI are frozen. Bare-metal network stack selection remains an open implementation dependency for the TCP upload test.

## 5.8 System and Operating-Mode Tests (`SYS`)

| Test ID | Test objective | Minimum stimuli / checks |
|---|---|---|
| SYS-001 | Startup and initialization | PS/DDR readiness, PL initialization, pool initialization, `INIT_DONE`, configuration and source readiness |
| SYS-002 | Functional test end-to-end | PC TCP upload → ARM validation/staging → MM2S → PL frame adapter → order book → ARM result comparison |
| SYS-003 | Backpressure under burst | PL deasserts `TREADY`; no accepted-event loss or source instability; TCP test path pauses/continues safely |
| SYS-004 | Validity ownership | Verify test-source, feed, book and trade-statistics validity transitions by owner and active mode |
| SYS-005 | Graceful quiesce/reset | Stop new submissions, quiesce, drain, capture final snapshot, reset and establish new stream epoch |
| SYS-006 | Fatal fault recovery | Inject fault while work is active; stop publication/acceptance, resolve outstanding work and reconstruct before resuming |
| SYS-007 | Mode isolation | Functional-test and live-feed sources are never mixed in one stream epoch; stale session events rejected |
| SYS-008 | Progress/watermark lifecycle | Accepted/published/retired progression agrees with event tracker, AXI completion and retirement obligations |
| SYS-009 | Full order-book regression | Long deterministic and randomized mixed-operation streams; Python comparison and structural invariants throughout |

## 5.9 Performance and Implementation Tests (`PERF`)

| Test ID | Measurement | Required reporting |
|---|---|---|
| PERF-001 | Sustained event throughput | Accepted, published and retired events/s; event mix, occupancy, clock, interval and transfer inclusion |
| PERF-002 | Event latency | Acceptance-to-retirement average, maximum observed and distribution; measurement boundary stated |
| PERF-003 | DMA/data movement | Transfer bytes/s, batch size, DMA setup/completion overhead and backpressure |
| PERF-004 | Memory traffic | DDR reads/writes, bytes/event, outstanding transaction occupancy and wait cycles |
| PERF-005 | FPGA implementation | LUT/FF/BRAM/DSP, WNS/TNS and implementation/timing status from Vivado reports |
| PERF-006 | Resource pressure | Event queue/forwarding occupancy, hash-chain length, sorted-list traversal and stall cycles |
| PERF-007 | CPU load | ARM processing time/utilization for test mode and later live-feed mode, with runtime disclosed |

The 100 MHz / 1 million events/s initial and 200 MHz / 10 million events/s stretch values remain provisional goals. They are not pass claims until benchmark methodology and achieved data are recorded. A higher clock does not by itself prove a higher event rate.

---

# 6. Assertions and Invariant Checking

Assertions/checkers should be added incrementally as the relevant blocks are implemented. The exact SVA syntax and binding structure are implementation details, but the properties below define the intended checks.

## 6.1 AXI4-Stream Assertions

- When `TVALID=1` and `TREADY=0`, the producer holds `TVALID`, `TDATA`, `TKEEP` and `TLAST` stable until handshake.
- A normalized event consists of exactly two accepted beats.
- Beat 0 has `TKEEP=0xFFFFFFFF` and `TLAST=0`.
- Beat 1 has `TKEEP=0x07FFFFFF` and `TLAST=1`.
- No event is admitted from an incomplete, malformed or incorrectly padded frame.
- `LAST_ACCEPTED` advances only when a complete event frame is accepted with tracking/storage context.

## 6.2 Order-Book Assertions

At minimum, check the structural invariants defined in `order_book_design.md`:

- Pointer value is validated before record dereference; `1024` is NULL, not a valid record index.
- No duplicate active order identifier exists.
- A record is not both active and present on its free list.
- Each active order belongs to exactly one price-level FIFO.
- FIFO previous/next links are mutually consistent.
- Every active price level appears exactly once in its hash structure and sorted side list.
- BUY price levels are descending and SELL price levels ascending.
- Price-level aggregate quantity/count agrees with its FIFO members.
- Free plus active record counts equal configured capacity at quiescent checkpoints.
- Event publication and retirement are monotonic and in acceptance order.
- No younger event observes a partially published older event.
- Invalid/fatal state cannot be reported as `BOOK_VALID`.

## 6.3 AXI Memory and Transaction Assertions

- Every issued read/write transaction has one live transaction context until its response is handled.
- No transaction ID/context is reused while outstanding.
- No write is considered complete until a successful response is received or the documented error path accounts for it.
- Same-record writes preserve the required version ordering.
- Forwarding entries are not overwritten or released before their dependencies and writeback obligations are complete.
- Reset/fault handling does not abandon live transactions and then reuse identifiers or buffers unsafely.

## 6.4 Control/Status Assertions

- RO status and identity registers are not modified by software writes.
- Reserved register bits read zero.
- `QUIESCED` indicates input admission stopped at a legal event boundary.
- `DRAINED` is not asserted while accepted events, required transactions or report obligations remain.
- Snapshot fields remain stable while a snapshot is valid.
- Progress watermarks are interpreted within the active stream epoch.
- `BOOK_VALID` is cleared on a fatal consistency/memory condition and is not restored merely by clearing an error bit.

---

# 7. Test Execution, Regression and Evidence

## 7.1 Test Case Record

Every executable test should have a concise specification containing:

| Field | Required content |
|---|---|
| Test ID | Stable identifier from Section 5 or an approved extension |
| Requirement/design trace | Related FR/OD/IF/DF/OB item or source section |
| Level | V1 unit, V2 block, V3 subsystem, V4 system, V5 board |
| Revision | RTL/software/document/interface revisions under test |
| Preconditions | Reset/configuration/book/validity state |
| Stimulus | Exact vector, event sequence, timing or fault injection |
| Expected result | Data, state, progress and error response |
| Pass criteria | Explicit Boolean conditions; no subjective pass |
| Evidence | Logs, waveforms, snapshots, reference diff, Vivado report or board record |
| Result | Planned, Implemented, Passed, Failed, Blocked or Not applicable |

## 7.2 Regression Suites

Recommended named suites:

- `protocol_vectors` — serialization, padding, stream frame and staging slot.
- `data_structures` — pointers, pools, hashes, FIFOs, sorted lists and aggregates.
- `book_directed` — all six initial book operations and invalid inputs.
- `pipeline_ordering` — forwarding, hazards, publication and retirement.
- `axi_memory` — DDR, AXI channels, transaction tracking, errors and reset.
- `arm_interface` — registers, commands, snapshots and interrupts.
- `dma_integration` — MM2S, ownership, cache maintenance and stream framing.
- `system_functional` — full TCP test-vector functional path and Python comparison.
- `live_feed` — MoldUDP64/ITCH sequence/recovery tests when that milestone is active.
- `performance` — separately controlled throughput, latency, bandwidth and resource reports.

A change to a shared contract requires the affected lower-level suites and all dependent regression suites to be rerun. The test report must identify which suites were run and which were skipped.

## 7.3 Failure Triage

For each failure:

1. Preserve the exact input vector/event sequence and random seed.
2. Capture the earliest point where observed behaviour diverges from expected behaviour.
3. Save relevant waveform, assertion, transaction and status-snapshot context.
4. Identify whether the discrepancy belongs to protocol, software, interface, memory, RTL logic, testbench or reference-model assumptions.
5. Fix the authoritative design/test source and add a regression case that prevents recurrence.

Do not modify the expected result only to make a test pass. If an assumption is incorrect, first reconcile the owning specification and then update the vector/oracle with a revision record.

---

# 8. Milestone Acceptance Criteria

## M0 — Contract and Test Infrastructure Ready

- Golden vectors exist for every supported normalized-event type.
- Shared vector format/version and expected canonical bytes are documented.
- Verification test IDs are linked to design requirements.
- Python reference model can load the same event definitions.

## M1 — PS/PL Control and DMA Bring-Up

- ARM reads identity/ABI/capability registers and confirms expected version.
- Configuration and initialization handshake completes with verified status.
- Known-pattern MM2S transfer reaches PL without data corruption.
- DMA buffer ownership and cache policy are demonstrated for the actual memory configuration.
- No order-book functionality is claimed merely because this milestone passes.

## M2 — Normalized Event Framing

- Serializer vectors match byte-for-byte.
- 64-byte slots are converted into exact two-beat event frames.
- Per-event `TKEEP`/`TLAST` are correct across multiple slots and batch boundaries.
- Backpressure does not change or drop an unaccepted beat.

## M3 — Single-Event Functional Book

- All six book operations pass directed tests.
- Unit-level data structures and invariants pass.
- Reference-model comparison passes at retired-event checkpoints.
- Invalid inputs do not publish partial state.

## M4 — Multi-Event Pipeline

- Forwarding, reservation and event-level publication tests pass.
- Out-of-order allowed DDR responses do not break ordered publication/retirement.
- Queue/buffer pressure causes safe stalls, not loss or corruption.
- Event-tag/epoch handling passes the declared rollover protocol.

## M5 — Integrated Functional System

- Full PC-to-ARM-to-DMA-to-PL test path passes on the board.
- Progress/status snapshots agree with test event ranges.
- Reset, DMA error and fault recovery tests complete without unsafe buffer/transaction reuse.
- All discrepancies against the Python model are resolved or explicitly waived with rationale.

## M6 — Live Feed Extension

- Feed-wide sequence handling is verified before instrument filtering.
- Directory updates, supported ITCH mapping, duplicate/gap handling and recovery tests pass using a controlled test feed/service.
- The selected software runtime/network stack is documented and its limits measured.
- Live `BOOK_VALID` is asserted only after a trusted starting state and continuous event application.

Trade-statistics and S2MM report acceptance is a separate extension milestone with its own frozen report ABI and tests.

---

# 9. Coverage and Completion Reporting

## 9.1 Functional Coverage

Track at least:

- Every normalized event type and every field-validity combination exercised.
- Every book operation and boundary case exercised.
- Both BUY and SELL sides; empty/non-empty side transitions.
- Existing/new price levels and head/middle/tail list positions.
- Hash hit, miss, collision-chain traversal and deletion cases.
- FIFO head/middle/tail/singleton removal.
- Pool empty/full and reservation pressure.
- AXI channel stalls, response timing variation, error responses and outstanding limits.
- Stream stall positions on each beat and DMA batch boundaries.
- Quiesce/reset/fault at idle, partial frame, in-flight event and outstanding transaction states.
- Validity transitions and stream-session changes.

Coverage closure is not only a percentage. Every required corner case must either be exercised or marked not applicable with a reason.

## 9.2 Completion Report

A milestone verification report should summarize:

- Design and tool revisions.
- Tests planned, implemented, passed, failed, blocked and waived.
- Functional coverage status and missing scenarios.
- Python-model mismatch count and unresolved issues.
- Assertion failures and waived assertions.
- Synthesis/implementation and timing results where applicable.
- Performance measurements and measurement boundaries.
- Known limitations, open dependencies and the next acceptance gate.

The future `performance_report.md` is the authority for measured performance values. This verification plan describes the measurement procedure, not the results.

---

# 10. Open Verification Dependencies

| ID | Dependency | Resolution required |
|---|---|---|
| VP-01 | Exact AXI DMA IP configuration and generated driver | Freeze in Vivado and selected ARM platform; run DMA tests against actual IP |
| VP-02 | AXI/DDR memory-model fidelity and simulator/BFM choice | Select tool and document supported protocol behaviour |
| VP-03 | Full order-book state observation path | Define test/debug readback or simulation scoreboard boundary for Python comparison |
| VP-04 | Shared golden-vector file schema | Agree serialization and version before C/Python/SystemVerilog implementations diverge |
| VP-05 | Bare-metal TCP/IP stack and Ethernet driver | Select BSP-supported implementation for PC upload test |
| VP-06 | Exact test-container header/integrity algorithm | Freeze in software architecture/test harness before file-level acceptance tests |
| VP-07 | Absolute PS address map, HP ports, clocks and IRQ IDs | Complete Vivado block design and capture generated reports |
| VP-08 | Final error encodings and register constants | Generate shared RTL/software definitions from approved interface ABI |
| VP-09 | S2MM report ABI and trade-statistics behaviour | Define before trade contribution/reversal tests |
| VP-10 | Snapshot/replay service and live feed recovery details | Confirm provider/service specifications before live-feed recovery acceptance |
| VP-11 | Counter widths, saturation and benchmark clear policy | Freeze in interface/performance specifications |
| VP-12 | Exact board acceptance test procedures and result archive | Define with the first integrated Arty Z7-20 build |

---

# References and Related Documents

1. `system_requirements.md` v0.7 — scope, functional requirements, recovery and provisional performance objectives.
2. `market_data_protocol.md` v1.0 — ITCH/MoldUDP64 semantics, normalized event fields, canonical serialization and stream framing.
3. `hardware_architecture.md` v0.7 — Zynq PS/PL topology, AXI/DMA, DDR3, clocks and reset.
4. `software_architecture.md` v0.3 — ARM software modules, runtime proposals, feed processing, staging and DMA ownership.
5. `data_flow.md` v0.4 — end-to-end event movement, operating modes, backpressure and recovery lifecycle.
6. `order_book_design.md` v0.4 — PL records, data structures, event operations, forwarding, publication/retirement and structural invariants.
7. `arm_fpga_interface.md` v0.2 — proposed register ABI, buffer ownership, snapshots, interrupts and reset handshakes.

---

**End of document — Version 0.1**
