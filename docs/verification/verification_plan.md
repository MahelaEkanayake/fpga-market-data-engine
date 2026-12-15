# Verification Plan

**Project:** FPGA-Accelerated Real-Time Financial Market-Data Processing Engine
**Document:** `verification_plan.md`
**Version:** 0.22
**Status:** M0.1 contract review and M0.2 host-side acceptance remain accepted. M0.3 is **passed and accepted at the Python verification layer**: the independent six-operation reference model, 78 directed tests, four semantic vectors/30 complete checkpoints, three deterministic randomized streams/11,100 events/12 full snapshots, and M0.3.5 machine-readable traceability have completed formal review. The M0.3.6 source commit was verified by a clean commit-bound eight-suite regression; its refreshed evidence is committed separately. TRACE validates the 48 PROT/INV/REF identifiers, linked artefacts and generated index, and executes all 20 declarative invariant corruption cases. M0.4 remains planned and M0.5 acceptance remains open. RTL, DMA, integration and board-level execution remain pending unless explicitly recorded otherwise.
**Target platform:** Digilent Arty Z7-20 / Zynq-7020 (`XC7Z020-1CLG400C`)
**Primary implementation languages:** SystemVerilog, C and Python
**Date:** 15 December 2026
**Aligned documents:** `system_requirements.md` v0.11; `market_data_protocol.md` v1.3; `hardware_architecture.md` v0.10; `software_architecture.md` v0.6; `data_flow.md` v0.7; `order_book_design.md` v0.7; `arm_fpga_interface.md` v0.5

---

## Document Status and Conventions

This document defines how the project will demonstrate functional correctness, interface conformance, fault handling and measured performance. It coordinates verification across protocol handling, ARM software, FPGA RTL, AXI/DDR data movement and the integrated Zynq system.

It is a verification plan, not evidence that every planned test has passed. A test is **implemented** only when an executable test or repeatable procedure exists. It is **passed** only when the recorded run satisfies the stated pass criteria for an identified source revision and test configuration. A design statement, planning diagram or successful synthesis alone is not proof of functional correctness.

The following status terms are used:

- **Planned** — the activity is specified but has not been implemented.
- **In progress** — part of the activity exists, but its full objective or acceptance criteria are not yet met.
- **Implemented** — a repeatable test or procedure exists and can be executed; this does not mean it has passed.
- **Passed** — the test completed and all pass criteria were met for a recorded design revision and scope.
- **Failed** — one or more pass criteria were not met.
- **Blocked** — execution depends on an unresolved tool, interface, board or external-service decision.
- **Not applicable** — explicitly outside the scope of the current milestone.
- **Not demonstrated** — available evidence does not yet establish the stated requirement, even if a related script or partial check exists.

A test may be passed at one verification layer and still be unimplemented at a later layer. For example, a Python model of AXI framing does not demonstrate that RTL obeys AXI4-Stream handshaking.

### Revision history

| Version | Description |
|---|---|
| 0.22 | Formally reviewed M0.3.5 PROT/INV/REF traceability and recorded M0.3.6 Python-layer acceptance, including its clean commit-bound eight-suite evidence and explicit scope boundaries. |
| 0.21 | Reconciled cross-document status/snapshot, memory-conservation, interrupt and diagram contracts; documented IF-16/IF-011/VP-13 as unresolved SPREAD ABI work; updated traceability and suite/report consistency. |
| 0.20 | Added a catalogue-driven Markdown master-index renderer and TRACE consistency check; aligned M0.3.5 status and the eight-suite inventory; synchronized verification-plan references across architecture and navigation documents. |
| 0.19 | Added machine-readable PROT/INV/REF catalogues and the verification-ID master index; created 20 executable JSON-defined invariant corruption cases; added the TRACE suite; made PROT-013 fixture inventory and its documented schema exception manifest-driven; added traceability catalogues to the source-manifest fingerprint. |
| 0.18 | Added M0.3.4 deterministic randomized replay, the RND suite, fixed SHA-256 stream definition, frozen 11,100-event corpus and 12 full checkpoints; updated REF-015 evidence, suite inventory and M0.3 roadmap. |
| 0.17 | Recorded M0.2 as passed and accepted from clean commit-bound six-suite evidence; synchronized milestone closeout instructions and package/documentation status; included rendered SVG diagrams in the source-manifest fingerprint. |
| 0.16 | Completed directed REF-013 structural-invariant coverage through INV-020; made invariant checking defensive against malformed records/queues and explicit about Boolean/range validation; updated REF coverage and M0.2 closeout evidence instructions. |
| 0.15 | Strengthened SEM corpus inventory and rejection-coverage guards; added the invariant checker and semantic runner to the evidence source fingerprint; made regression log root paths repository-relative. |
| 0.14 | Added versioned M0.3.3 semantic order-book vectors and the SEM suite; aligned M0.2 clean commit-bound acceptance procedure, REF traceability, milestone sequence and six-suite package documentation. |
| 0.12 | Added deterministic SHA-256-counter generation for a versioned 60-event corpus (10 per supported operation); added byte-for-byte regeneration and corpus-hash checks, independent/schema/production serializer cross-checks, per-field type/range/missing-field/offset tests, reserved-zero/timestamp/padding checks, registered the GEN suite, and synchronized M0.2 status and package documentation. |
| 0.11 | Strengthened PROT-013 so all seven NT inputs are otherwise-valid normalized events with one targeted invalid property; assert the expected JSON Schema validator/property, including NT-007 `required` and NT-005/006 integer-type failures; synchronized fixture and evidence descriptions. |
| 0.10 | Extended PROT-013 to reject incomplete normalized-event candidates and schema-check all seven NT negative inputs (including missing-field, float and Boolean cases); asserted fixture inventories and all eight PROT-001 schema passes; recorded M0.1 normative contract review and corrected PROT totals. |
| 0.9 | Added PROT-013 automated Draft 2020-12 schema validation across discovered normalized-event instances in PROT fixtures; documented the REPLACE cross-property inequality limitation and synchronized the PROT runner/report. |
| 0.8 | Strengthened PROT-008 to use the configured reference-model session API; added PROT-012 metadata endpoint, invalid-boundary, filtered-sequence-gap and canonical field-extraction checks; updated M0.1 traceability and PROT evidence scope. |
| 0.7 | Corrected PROT-002 vector count and PROT-003 scope; clarified simulator selection and lifecycle milestone namespace. |
| 0.6 | Added PROT-011 with 30 event-specific invalid vectors across all six operations; traced each required/unused field to its tests; recorded reference-model no-mutation checks and remaining schema/session/metadata closeout work. |
| 0.5 | Updated the M0 verification baseline to the six-operation normalized-event contract and the 68-test directed reference-model suite; added normalized-event schema references and PROT-009/010 scope. |
| 0.4 | Recorded the implemented independent Python order-book engine and its initial 54 passing directed tests; activated REF in the suite registry; updated the four-suite regression and clarified remaining semantic-vector/randomized coverage gaps. |
| 0.3 | Reviewed M0 status against the PROT execution log; corrected the stale PROT-001 coverage statement; separated serializer, transport-reference, order-book-reference and hardware verification; updated M0.1–M0.5 status and defined the M0 closeout sequence. |
| 0.2 | Added the staged M0.1–M0.5 contract/test-infrastructure roadmap, decomposed M0.3 into reference-model development steps, introduced explicit reference-model test IDs, recorded the current Python verification baseline and clarified Python-versus-RTL evidence boundaries. |
| 0.1 | Initial system verification strategy covering protocol vectors, RTL unit/block testing, AXI/DDR and DMA integration, Python reference-model comparison, software tests, board bring-up, fault injection, traceability and evidence recording. |

Revision identifier 0.13 has no separately published entry in the supplied revision history. The gap is intentionally preserved; later revision identifiers are not renumbered.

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
- AXI DMA MM2S input transfer; optional future S2MM status export only if separately approved and specified.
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
- Trade statistics, normalized `TRADE` / `TRADE_REVERSAL` events, Match Number ledgers, trade reversals and their report ABI.
- Multiple instruments or multiple independent order books.
- Demonstration of the 4,096-order stretch capacity.
- A worst-case latency guarantee unless a separate bounded-analysis method is completed.

The live-feed stage is a later acceptance layer. Functional correctness of the book engine can be established first using deterministic normalized test vectors. The Python reference model rejects unsupported normalized codes `0x07` and `0x08` without mutating the displayed book. It does not model trade statistics or a Match Number ledger.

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
| V1 — Unit verification | Hash functions, pointer checks, free lists, queues, lists, arithmetic, serializer, parser and Python reference-model functions | Unit test logs and directed vectors | Unit tests pass and local invariants hold |
| V2 — RTL block/interface verification | AXI4-Lite register bank, stream adapter, DDR record master, event tracker and forwarding structures | Self-checking SystemVerilog testbench, assertions and waveforms | Protocol/handshake behaviour passes block-level tests |
| V3 — Subsystem verification | Complete order-book engine, DMA path and ARM software services | Scoreboards, memory model, software logs and reference comparisons | All six book operations pass and state remains consistent |
| V4 — System simulation/integration | ARM-to-PL lifecycle, source modes, DMA batches, error/recovery and reset | Integrated simulation or co-simulation logs and captured status | No loss/duplication/reordering; progress/validity lifecycle passes |
| V5 — Board verification | Vivado implementation on Arty Z7-20, PS software, DDR and actual DMA/interrupt paths | Bitstream/build reports, serial logs, test results and hardware measurements | Board-level acceptance tests pass for the demonstrated configuration |

A level may be partially applicable when a dependency is not yet implemented. The report must state `BLOCKED` or `NOT APPLICABLE`; it must not be reported as passed. Python reference-model tests are V1 software verification. They are not substitutes for V2 RTL or V5 board verification.

## 2.2 Verification Principles

1. **Independent oracle:** the Python reference model must implement the protocol semantics independently of the RTL data structures and update implementation.
2. **Shared event vectors:** Python serialization, C/ARM decoding and SystemVerilog testbench logic must use common, versioned golden vectors for the canonical event image and stream framing.
3. **Check at retirement:** order-book state comparisons are made after the corresponding event has retired, or at an explicitly defined stable checkpoint. Input acceptance or DMA completion is not a substitute for event completion.
4. **Deterministic first, randomized second:** every randomized failure must be reproducible from the recorded seed and exact event sequence. Directed edge cases remain mandatory.
5. **Fault injection:** memory delays, channel stalls, malformed frames, invalid events, reset requests and selected AXI error responses must be introduced deliberately.
6. **No silent loss:** all submitted event ranges must be accounted for as accepted, not accepted, rejected, retired or explicitly invalidated/replayed.
7. **Separate validity:** `TEST_SOURCE_VALID`, `FEED_VALID` and `BOOK_VALID` are checked according to their distinct owners and meanings.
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

Verilator and GTKWave are preferred open-source RTL simulation/waveform candidates in the SRD, but the final simulator, AXI VIP/BFM product and coverage tooling are not frozen by this plan; VP-02 tracks that decision. The project may use vendor VIP or project-owned SystemVerilog BFMs; whichever is selected must be versioned and documented.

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
- Price-level membership, aggregate quantity and active-order count.
- Feed-defined FIFO time priority within each price level.
- BUY descending and SELL ascending price ordering.
- Best bid, best ask and spread availability rules.
- The six initial book-changing operations.
- Semantic rejection and the expected validity/error outcome where specified.
- Rejection of unsupported normalized event codes without displayed-book mutation.

The reference model should favour a simple independent representation. A suitable initial representation is an order dictionary keyed by order reference number and a price-level mapping keyed by `(side, price)`, with each level holding order IDs in FIFO order. Aggregate quantities and counts should be derived from active orders during checking, or independently cross-checked if cached in the model. The Python model must not imitate RTL pointer, hash-chain or forwarding implementations merely to make the two implementations look alike.

For every test sequence, the model records expected state after each event or explicitly selected checkpoint. The RTL comparison point must be identified as retired-event progress, not DMA completion.

### 4.2.1 Event-processing contract

The model processes the normalized event types according to `market_data_protocol.md` and `order_book_design.md`. The initial displayed-book operations are:

- `ADD`
- `EXECUTE`
- `EXECUTE_WITH_PRICE`
- `CANCEL`
- `DELETE`
- `REPLACE`

Invalid events must have a defined outcome. Where the authoritative design specifies rejection, the reference model must preserve the pre-event displayed-book state and report the expected rejection/error classification. The exact invalid-event policy must not be invented in the model; unresolved semantics must be recorded against the owning specification.

The model must reject normalized codes `0x07` and `0x08` as unsupported. Rejection must be atomic and must not modify the displayed-book snapshot. No trade-statistics behaviour is modelled.

### 4.2.2 M0.3 development sequence

| Step | Task | Required outcome | Current status |
|---|---|---|---|
| M0.3.1 | Establish the independent reference-model architecture and state representation | Inputs, outputs, state representation, event semantics, rejection behaviour and comparison checkpoints documented | **Implemented** — contract and architecture are documented |
| M0.3.2 | Complete directed event and invariant coverage | Directed tests cover six operations, FIFO, price levels, unsupported codes, rejection atomicity and structural invariants | **Implemented** — 78 directed tests pass; REF-013 checks INV-001 through INV-020, including malformed keys/records/queues, cross-queue membership and read-only behaviour |
| M0.3.3 | Create versioned semantic JSON vectors | Ordered stateful events, expected result/error and complete expected snapshot after each event are stored and replayed | **Implemented at Python level** — four versioned scenarios, 30 event checkpoints, fixed inventory/coverage assertions and source fingerprinting |
| M0.3.4 | Add deterministic randomized replay | Named deterministic algorithm/version, seed, saved event input, per-event invariant checks and reproducible output checkpoints | **Implemented at Python level** — `sha256-domain-counter-v1` v1.0.0; three frozen seed/length streams (11,100 events); per-event results/errors/invariants/digests; 12 full snapshots; registered RND suite |
| M0.3.5 | Close REF requirement and invariant coverage | REF-001 through REF-015 mapped to executable evidence or an explicit rationale for any exclusion | **Passed — Python-layer review accepted** — 48 PROT/INV/REF identifiers are indexed in versioned JSON; the REF mappings were reviewed against the stated requirements and executable tests/vectors; TRACE validates references and executes all 20 declarative INV corruption cases; generated Markdown index agrees with the catalogues |
| M0.3.6 | Complete M0.3 acceptance evidence | Clean commit-bound REF/SEM/RND/TRACE execution, repeatability and complete requirement traceability | **Passed — Python-layer M0.3 accepted** — source commit recorded as HEAD from a clean working tree; all eight active suites passed; refreshed evidence committed separately |

Current reference-model implementation includes the six displayed-book operations, directed event-sequence tests, invariant checking, and a versioned semantic vector set. The model rejects unsupported unsigned 8-bit event codes without changing displayed-book state. The 78-test REF suite, four-scenario SEM suite, three-vector RND suite and machine-readable TRACE catalogue/corruption checks are Python-level evidence. The semantic vectors store a complete expected snapshot after every event and explicitly verify rejection atomicity. RND stores 11,100 state-aware event inputs, expected result/error classifications, a state digest after every event and 12 complete snapshots; it verifies four random-stream known answers and byte-identical corpus regeneration. REF-013 has directed checks for INV-001 through INV-020, including malformed price-level keys, invalid side/price values, cross-queue membership, malformed order records and FIFO queues, Boolean/range validation, best-price derivation and checker non-mutation. REF-015 deterministic randomized replay is implemented in the RND suite. M0.3.5 adds the 48-entry PROT/INV/REF machine-readable catalogue; TRACE verifies exact inventories, all referenced artifacts, the generated Markdown index and all 20 declarative invariant corruption cases. The M0.3.5 traceability review and M0.3.6 Python-layer acceptance are complete. Completing a Python model does not establish that the FPGA implements the same behaviour; it establishes the independent expected result against which the FPGA can later be checked.

## 4.3 Comparison Boundary

The first implementation must provide a documented means to inspect enough FPGA state for comparison. That may be a test/debug readback path, host-visible snapshot registers or a simulation-only hierarchical checker. The final full-order-book export ABI is not defined by the current interface specification; until it is, tests must state which externally visible values and internal simulation structures are checked.

---

# 5. Verification Suites and Test Catalogue

Test IDs below are stable identifiers intended for traceability. Detailed vectors, exact expected values and executable procedures are maintained with the test source code as implementation is developed.

## 5.1 Protocol and Serialization Tests (`PROT`)

| Test ID | Test objective | Minimum stimuli / checks |
|---|---|---|
| PROT-001 | Logical field contract | Valid vectors cover the six supported event types; verify field widths, field-validity rules and unused-field zeroing |
| PROT-002 | Canonical 59-byte serializer | Check byte-for-byte output for the nine supplied canonical images, including 64-bit IDs, sequence, timestamp and boundary prices/quantities |
| PROT-003 | Canonical padding | Verify the seven zero pad bits in the canonical 59-byte image; reject a non-zero pad-bit mutation. Reserved/unused event fields are checked by PROT-010/PROT-011. |
| PROT-004 | AXI4-Stream mapping | Verify lane 0 is `TDATA[7:0]`, beat 0/1 byte placement, `TKEEP` and per-event `TLAST` |
| PROT-005 | 64-byte staging adapter | Verify 59 canonical bytes plus five zero slot-padding bytes; reject non-zero slot padding and invalid lengths |
| PROT-006 | DMA batch framing | One slot, multiple slots, batch boundaries and back-to-back batches; `TLAST` remains per event, not per batch |
| PROT-007 | Stream backpressure | Random stalls on `TREADY`; source `TVALID`, `TDATA`, `TKEEP` and `TLAST` remain stable until handshake |
| PROT-008 | Event/session validation | Exercise `OrderBook(expected_session_id=...)`; matching session applies; stale/future session returns `SESSION_MISMATCH` without book mutation; unconfigured behaviour is explicit |
| PROT-009 | Unsupported event-code rejection | Reject `0x07`, `0x08`, zero, and other unsupported normalized event codes without book mutation |
| PROT-010 | Reserved-zero and timestamp bounds | Reject non-zero execution-price, Match Number or event-flag fields; reject timestamps with non-zero upper 16 bits |
| PROT-011 | Event-specific field validity matrix | For all six operations, reject zero required values and non-zero unused values; reject equal REPLACE IDs; prove no mutation in the reference model |
| PROT-012 | Metadata boundaries and canonical field extraction | Check zero/maximum/invalid ranges for feed sequence, ITCH timestamp and session ID; validate expected-session configuration; prove field values survive canonical serialization/extraction; accept filtered-event sequence gaps |
| PROT-013 | Automated JSON Schema fixture regression | Meta-validate Draft 2020-12 normalized-event schema; validate all discovered PROT normalized-event instances; require each NT-001..NT-007 input to demonstrate its expected validator/property (with documented companion enum errors for float/Boolean); guard fixture inventory and retain explicit REPLACE inequality exception |

### 5.1.1 Current host-side verification baseline

The current repository has eight active Python verification suites (`GV`, `GEN`, `NT`, `PROT`, `REF`, `SEM`, `RND`, `TRACE`). Their latest run-specific results and Git provenance are recorded in `verification/reports/evidence/m0_regression.log`. The M0.2 acceptance run was a historical six-suite baseline; do not use that historical suite count to describe the current runner. The current suite units are:

- Golden-vector regression: `GV-001` through `GV-007` — 7/7 passed.
- Negative-test regression: `NT-001` through `NT-007` — 7/7 passed.
- GV reports 7/7 golden vectors passed; NT reports 7/7 negative cases passed. These use different evidence units and are not combined into a single count.
- Python protocol/reference scripts `PROT-001` through `PROT-013` — 13/13 scripts passed; PROT-011 covers 30 event-specific negative cases, PROT-012 covers metadata boundaries and field extraction, and PROT-013 validates 89 normalized-event instances from PROT fixtures plus seven NT negative inputs against the JSON Schema, asserting each NT fixture's intended validator and property.
- Independent Python order-book reference model — 78/78 directed unit tests passed under REF; four versioned semantic vectors with 30 complete snapshots pass under SEM. These are software-oracle checks, not RTL verification.
- Deterministic randomized replay — RND replays three fixed seeded streams totalling 11,100 events, checks per-event results/errors/invariants/state digests and compares 12 complete snapshots.
- Machine-readable traceability — TRACE maps 13 PROT, 20 INV and 15 REF identifiers, executes 20 declarative INV corruption cases and checks the generated Markdown index against the JSON catalogues.
- Generated normalized-event corpus — GEN checks 60 versioned objects (10 per operation), byte-identical regeneration and schema/oracle/serializer agreement.
- The current PROT execution log reports eight valid normalized book-event examples in PROT-001 and nine byte-for-byte canonical vectors in PROT-002. Unsupported codes `0x07`/`0x08` are covered by PROT-009; reserved-zero fields and the 48-bit timestamp bound are covered by PROT-010; event-specific invalid field combinations across the six operations are covered by 30 PROT-011 vectors; metadata minima/maxima and invalid boundary cases are covered by PROT-012; PROT-013 automates schema meta-validation and validates 89 PROT instances plus seven NT negative inputs; each NT fixture is otherwise valid and must produce its expected validator/property error (including the required-field, integer-type, enum and maximum rules).

The counts are different kinds of units: GV counts golden vectors, NT counts negative test cases, PROT counts executable protocol scripts, REF counts Python unit tests and SEM counts stateful vectors/checkpoints. These figures must not be added and presented as one total test count. They also do not measure complete semantic or hardware coverage.

The PROT-001 evidence below supersedes the earlier “not yet demonstrated” entry found in the initial M0 status table. The execution log demonstrates one valid supplied example for each listed event category. It does not exhaustively cover every possible field-validity combination.

| Requirement / behaviour | Test ID | Current evidence and status | Remaining evidence required |
|---|---|---|---|
| One valid example for every supported event category | PROT-001, PROT-013 | **Demonstrated at Python level (M0.1 accepted):** eight examples cover ADD BUY/SELL, CANCEL, DELETE, EXECUTE, EXECUTE_WITH_PRICE variants and REPLACE and pass schema, independent oracle and semantic serializer | Hardware/RTL receiver verification remains pending |
| Field widths and field-validity rules | PROT-001, PROT-008–PROT-013, NT-001–NT-007 | **Demonstrated at Python level (M0.1 accepted):** width/type/required-field negatives with targeted schema-rule assertions (NT/PROT-013), unsupported codes (PROT-009), reserved-zero/timestamp bounds (PROT-010), 30-case six-operation matrix (PROT-011), metadata boundaries and canonical extraction (PROT-012), configured OrderBook session API (PROT-008) and Draft 2020-12 schema regression (PROT-013) all pass | RTL receiver-side enforcement remains pending |
| Canonical serialization | GV-001–GV-007, PROT-002 | **Demonstrated for supplied vectors:** 7 GV vectors and 9 PROT canonical images passed byte-for-byte | Preserve hand-calculation/review provenance for each expected image; add any uncovered boundary patterns |
| Seven canonical padding bits | PROT-003 | **Python reference check passed:** canonical padding checked and non-zero padding mutation rejected | Verify receiver-side rejection in RTL; reserved-zero event fields are covered separately by PROT-010/PROT-011 |
| AXI4-Stream two-beat mapping | PROT-004 | **Python reference mapping passed; RTL not implemented/demonstrated** | Implement and simulate lane order, `TKEEP`, `TLAST` and actual handshake behaviour |
| 64-byte DDR staging-slot representation | PROT-005 | **Python reference checks passed; PL adapter not implemented/demonstrated** | Implement and test slot alignment, 59-byte extraction, five zero slot-padding bytes and invalid-slot handling |
| DMA batch framing | PROT-006 | **Python reference checks passed; DMA/PL path not implemented/demonstrated** | Verify multiple slots, back-to-back batches, transfer lengths and per-event framing through actual DMA and PL logic |
| AXI4-Stream backpressure | PROT-007 | **Python handshake model passed; RTL stall behaviour not demonstrated** | RTL simulation must prove `TVALID`, `TDATA`, `TKEEP` and `TLAST` remain stable while stalled, including stalls on both beats |
| Stream-session validation | PROT-008 | **Configured Python OrderBook API passed:** matching session applies; stale/future session rejects atomically | Implement and verify active-session acceptance and stale/unexpected-session handling in the receiving hardware path |

The suite-level pass result and requirement coverage are separate. A script can pass every case it contains while broader requirement coverage remains partial. Python reference results do not count as RTL, DMA or board-level acceptance.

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

## 5.2 Python Reference-Model Tests (`REF`)

These tests verify the Python oracle itself before it is used to judge RTL. They are software-level tests and must not be reported as FPGA verification.

| Test ID | Test objective | Minimum stimuli / checks |
|---|---|---|
| REF-001 | Model construction and empty state | Empty order map and price-level map; no best bid/ask; spread unavailable; zero order/level counts |
| REF-002 | Basic order and price-level state | BUY/SELL orders; create and reuse a `(side, price)` level; separate BUY and SELL levels at the same numeric price |
| REF-003 | FIFO priority | Append multiple orders at one level; preserve insertion priority; remove head, middle and tail without reordering survivors |
| REF-004 | Price ordering and best prices | BUY levels descending; SELL levels ascending; best bid/ask updates and empty-side handling |
| REF-005 | ADD semantics | New order, existing level, new best/middle/worst level, duplicate active ID, zero/invalid quantity and configured capacity boundary |
| REF-006 | CANCEL semantics | Partial cancel, exact full cancel, unknown order, zero quantity, over-remaining quantity and empty-level removal |
| REF-007 | DELETE semantics | Delete sole order and head/middle/tail order; verify order/level removal and unknown-ID rejection |
| REF-008 | EXECUTE semantics | Partial/full execution, stored order price use, remaining quantity and aggregate updates |
| REF-009 | EXECUTE_WITH_PRICE semantics | Partial/full quantity reduction; stored display price remains unchanged; no execution-price or Printable metadata enters the book-only contract |
| REF-010 | REPLACE semantics | Same-price and changed-price replacement, identifier change, empty old level, destination level insertion and invalid replacement cases |
| REF-011 | Unsupported normalized-code rejection | Codes `0x07`, `0x08` and unknown codes are rejected atomically without displayed-book mutation |
| REF-012 | Invalid-event atomicity | Rejected semantic event leaves the prior displayed-book state unchanged and returns the specified error/outcome |
| REF-013 | Invariant checks | Order/level membership, FIFO uniqueness, aggregate quantity/count, side sorting, best prices and spread remain consistent |
| REF-014 | Mixed directed sequence | Multiple event types on both sides; compare complete expected state after every event |
| REF-015 | Deterministic randomized sequence | Fixed seed, saved event sequence, invariant checks after each event and reproducible expected-state output |

The `REF` suite currently passes 78 directed Python unit tests; the `SEM` suite replays four versioned semantic vectors across 30 complete per-event checkpoints; the `RND` suite replays three fixed seeded streams totalling 11,100 events and compares 12 full snapshots. Directed coverage includes FIFO head/tail deletion and tail cancellation with surviving members, sorted BUY/SELL level insertion and best-price promotion, ADD maximum and out-of-range model fields, invalid REPLACE fields, all 250 unsupported unsigned 8-bit event codes, complete snapshots after every event in a mixed seven-event sequence, and explicit corruption coverage for every invariant code INV-001 through INV-020. The invariant checker reports malformed order records and FIFO queues without mutating or repairing the book, and rejects Boolean values in integer-valued structural fields. Versioned semantic JSON vectors are implemented in `SEM`; deterministic randomized replay with saved inputs is implemented in `RND` and specified in `m0_3_randomized_replay.md`.

## 5.2.1 Deterministic Randomized Replay Suite (`RND`)

RND implements REF-015 at the Python reference-model layer. The versioned corpus uses `sha256-domain-counter-v1` v1.0.0 and three fixed seed/length pairs (100, 1,000 and 10,000 events). It freezes all normalized-event inputs, expected status/error classifications and a SHA-256 digest of the full logical snapshot after every event; four complete snapshots per stream are also stored.

The runner validates both Draft 2020-12 schemas, verifies four random-stream known answers, byte-compares deterministic regeneration with the frozen corpus, checks feed-sequence monotonicity, and compares each replay result/error, rejection atomicity, invariant result, per-event state digest and complete snapshot. Every stream must exercise all six supported operations. The exact algorithm, seeds, corpus path and commands are maintained in [`m0_3_randomized_replay.md`](m0_3_randomized_replay.md).

RND is a Python-level randomized oracle check. It does not model concurrent RTL execution, AXI response ordering, backpressure, DDR/BRAM latency or DMA.

## 5.2.2 Machine-Readable Verification ID Traceability (`TRACE`)

TRACE validates the machine-readable identifier catalogues and executes the declarative invariant corruption cases. It is an index/consistency suite, not a replacement for PROT, REF, SEM or RND execution.

Authoritative catalogue entry point: [`verification_id_master_index.md`](verification_id_master_index.md). The index points to:

- `verification/traceability/protocol_requirements_v1.json` — PROT-001 through PROT-013, including scripts, fixture roots, schema and host/hardware status.
- `verification/traceability/invariant_cases_v1.json` — INV-001 through INV-020, with a restricted named corruption operation, expected violation set and mapped directed test method for each case.
- `verification/traceability/reference_requirements_v1.json` — REF-001 through REF-015, mapped to concrete Python test methods, suites, semantic/randomized vectors, case-catalogue selectors where applicable and execution evidence.
- `verification/traceability/verification_id_master_index_v1.json` — namespace ranges and catalogue/schema/runner locations.

All three catalogues are validated by `traceability_catalog_v1.schema.json`; the master index and PROT-013 fixture manifest have their own Draft 2020-12 schemas. TRACE verifies exact identifier inventories, referenced source/test/method/vector/case-catalogue/evidence paths, active suite references and PROT-013 fixture inventory. It applies only allowlisted JSON-described invariant mutations; arbitrary code is never evaluated from a fixture. The checker requires the complete observed invariant-code set to match each case's expected set.

Run only traceability checks with:

```bash
python3 verification/python/run_m0_regression.py --only TRACE
```

Run the direct traceability runner with:

```bash
python3 verification/python/traceability/run_traceability.py
```

The PROT-013 inventory contract is maintained in `verification/traceability/prot013_schema_regression_manifest_v1.json`; the PROT-013 test reads this file instead of keeping fixture counts and schema-exception paths only in Python constants.

## 5.3 RTL Unit and Data-Structure Tests (`UNIT`, `DS`)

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

The detailed record fields and structural invariants remain owned by `order_book_design.md`. These test IDs do not freeze record layouts that are still marked provisional.

## 5.4 Displayed-Book Event Tests (`BOOK`)

Each operation is tested from controlled starting states and compared against the Python reference model.

| Test ID | Operation | Minimum directed cases |
|---|---|---|
| BOOK-ADD | `ADD` | First order on side; existing price level; new best/middle/worst level; duplicate active ID; full record pool; valid allocation and FIFO append |
| BOOK-CANCEL | `CANCEL` | Partial reduction; exact full reduction; invalid zero/over-remaining quantity; unknown order; aggregate update; removal when remaining quantity becomes zero |
| BOOK-DELETE | `DELETE` | Remove sole order at level; head/middle/tail order; remove level when last order disappears; unknown ID |
| BOOK-EXEC | `EXECUTE` | Partial and full execution; use stored order price; update remaining quantity and price-level aggregate |
| BOOK-EXECPRICE | `EXECUTE_WITH_PRICE` | executed quantity updates remaining quantity; source Printable/execution metadata is discarded before normalization |
| BOOK-REPLACE | `REPLACE` | Same-price replacement; new price; old level becomes empty; new level insertion; identifier change; resource-pool capacity boundary and same-event level reuse if implemented |
| BOOK-SEQ | Event sequence | Mixed valid event sequence, consecutive operations on same order/level, and repeated best-price changes |
| BOOK-INVALID | Invalid semantic event | Duplicate ID, unknown order, quantity underflow, invalid type/side/reserved bit; no partial publication |

Initial book-engine acceptance covers only the six supported operations. Normalized codes `0x07`, `0x08` and unknown values are rejected; there is no trade-statistics subsystem or later trade-statistics milestone in this project.

## 5.5 AXI, DDR and Memory Tests (`MEM`, `AXI`)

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

## 5.6 Pipeline, Forwarding and Ordering Tests (`PIPE`)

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

## 5.7 AXI4-Lite and ARM–FPGA Interface Tests (`IF`)

| Test ID | Test objective | Minimum stimuli / checks |
|---|---|---|
| IF-001 | Identity/capability | Read device ID, ABI version, hardware revision and capability; unsupported major ABI rejected by software |
| IF-002 | Access semantics | RO/RW/WO/W1P/W1C behaviour, reserved bits read zero and invalid writes handled as specified |
| IF-003 | Configuration validation | Base alignment, capacities, pool ranges, overlap, supported mode and apply only in safe state |
| IF-004 | Command state machine | Init, apply, quiesce, resume, invalidate and graceful reset; illegal-state commands rejected and recorded |
| IF-005 | Quiesce versus drain | Quiesce with partial frame/in-flight work; `DRAINED` only after accepted events, required book-state writes and AXI transaction responses complete |
| IF-006 | Coherent snapshots | Capture/release, stable multiword fields, snapshot ID and no torn progress values |
| IF-007 | Progress identity | Session ID + event tag + source feed sequence context; acceptance, publication and retirement are distinct |
| IF-008 | Interrupts | Sticky sources, masks, acknowledgements, simultaneous sources and DMA IRQ separation |
| IF-009 | Error capture | First-error context, error acknowledgement and no implicit restoration of `BOOK_VALID` |
| IF-010 | Timeout/recovery | Every software wait bounded; timeout captures diagnostics and enters documented recovery path |
| IF-011 | SPREAD ABI | After IF-16 is frozen, verify signed/unsigned representation, empty-side validity, crossed-book values and full-range arithmetic/overflow against the register ABI |

The register map is currently a proposed ABI. These tests become executable against RTL once the register bank and shared software/RTL definitions are instantiated.

## 5.8 DMA and Software Tests (`DMA`, `SW`)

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

## 5.9 System and Operating-Mode Tests (`SYS`)

| Test ID | Test objective | Minimum stimuli / checks |
|---|---|---|
| SYS-001 | Startup and initialization | PS/DDR readiness, PL initialization, pool initialization, `INIT_DONE`, configuration and source readiness |
| SYS-002 | Functional test end-to-end | PC TCP upload → ARM validation/staging → MM2S → PL frame adapter → order book → ARM result comparison |
| SYS-003 | Backpressure under burst | PL deasserts `TREADY`; no accepted-event loss or source instability; TCP test path pauses/continues safely |
| SYS-004 | Validity ownership | Verify test-source, feed and book validity transitions by owner and active mode |
| SYS-005 | Graceful quiesce/reset | Stop new submissions, quiesce, drain, capture final snapshot, reset and establish new stream epoch |
| SYS-006 | Fatal fault recovery | Inject fault while work is active; stop publication/acceptance, resolve outstanding work and reconstruct before resuming |
| SYS-007 | Mode isolation | Functional-test and live-feed sources are never mixed in one stream epoch; stale session events rejected |
| SYS-008 | Progress/watermark lifecycle | Accepted/published/retired progression agrees with event tracker, AXI completion and retirement obligations |
| SYS-009 | Full order-book regression | Long deterministic and randomized mixed-operation streams; Python comparison and structural invariants throughout |

## 5.10 Performance and Implementation Tests (`PERF`)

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
- `DRAINED` is not asserted while accepted events, required book-state writes or AXI transaction responses remain outstanding.
- Snapshot fields remain stable while a snapshot is valid.
- Progress watermarks are interpreted within the active stream epoch.
- `BOOK_VALID` is cleared on a fatal consistency/memory condition and is not restored merely by clearing an error bit.

## 6.5 Python Reference-Model Invariants

The Python model must check its own logical consistency independently of the FPGA implementation. At minimum:

- Every active order ID appears exactly once in the order map.
- Every active order belongs to exactly one `(side, price)` level.
- Every order ID in a level FIFO exists in the order map and agrees with that level's side and price.
- No order ID appears twice in one or multiple level FIFOs.
- Every non-empty price level contains at least one active order; empty levels are removed.
- A level's derived aggregate quantity equals the sum of remaining quantities of its FIFO members.
- A level's derived order count equals the number of FIFO members.
- BUY levels are ordered from highest to lowest price; SELL levels are ordered from lowest to highest price.
- Best bid is the highest active BUY price; best ask is the lowest active SELL price; spread is defined only when both sides are non-empty.
- A rejected event leaves the displayed-book state unchanged, except for separately specified diagnostic/error state.
- After each accepted event, the model's state is internally consistent.

These Python checks validate the oracle's own representation. RTL structural assertions remain separately required for the hardware implementation.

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
| Result | Planned, In progress, Implemented, Passed, Failed, Blocked or Not applicable |

## 7.2 Regression Suites

Recommended named suites:

- `protocol_vectors` — serialization, padding, stream frame and staging slot.
- `reference_model` — Python order-book model state, event semantics, invariants and semantic vectors.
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

## 7.4 M0 Test-Infrastructure Completion Rules

M0 is complete only when all five submilestones below have their stated deliverables and evidence. A passed serializer regression alone does not close M0.

- M0.1 must establish a reviewed, versioned test-vector contract and golden-vector specification.
- M0.2 must generate and verify canonical vectors reproducibly, including positive and negative cases.
- M0.3 must provide the independent Python book oracle, versioned semantic regression vectors and deterministic replay.
- M0.4 must provide consistent C/SystemVerilog interface definitions and checks against the protocol contract.
- M0.5 must provide repeatable test discovery/execution, result reporting and preserved evidence.

---

# 8. Milestone Acceptance Criteria

## 8.1 M0 — Contract and Test Infrastructure

M0 is divided into the following ordered submilestones. These verification milestones use the `M0.x` namespace and are distinct from the SRD lifecycle milestones `SRM-01`–`SRM-10`:

The five milestones have distinct ownership. GV/GEN/NT/PROT/REF/SEM/RND/TRACE are the eight active host-side suite identifiers, not milestone numbers. In particular, PROT tests do not constitute the order-book reference model.

| Test group | Primary M0 ownership | What it proves at the current software level |
|---|---|---|
| GV | M0.1/M0.2 | Supplied hand-calculated golden inputs serialize to expected canonical bytes |
| GEN | M0.2 | Versioned 60-event corpus (10 per operation) regenerates byte-identically; schema, independent oracle and production serializer agree; all ABI field-width and profile checks pass |
| NT | M0.2 | Selected malformed/out-of-range inputs are rejected by the Python serializer |
| PROT-001/002 | M0.1/M0.2 | Supplied valid event-category examples and canonical serialization vectors pass |
| PROT-003 | M0.1/M0.2 | Canonical seven-bit padding is checked and a non-zero padding mutation is rejected by the Python reference checker; reserved-zero event fields are tested in PROT-010/PROT-011 |
| PROT-004/005/006/007/008/009/010 | M0.2 reference-contract work; later hardware counterparts belong to M1/M2 and RTL verification | Python reference mapping for AXI beats, staging slots, batches, backpressure, sessions, unsupported codes and reserved-zero/timestamp rules; not actual RTL/DMA behaviour |
| PROT-011 | M0.1/M0.2 | Thirty event-specific invalid cases across six operations; independent protocol oracle, semantic serializer rejection and reference-book no-mutation checks |
| PROT-012 | M0.1/M0.2 | Metadata minima/maxima and invalid boundaries; configured-session API; canonical field extraction and filtered-sequence gap acceptance |
| PROT-013 | M0.1/M0.2 | Draft 2020-12 meta-validation and automated schema acceptance/rejection for all discovered PROT normalized-event instances plus NT-001..NT-007; per-fixture expected validator/property assertions; explicit REPLACE inequality limitation |
| REF | M0.3 | Logical order-book state transitions, invariants and expected state after event sequences |
| SEM | M0.3 | Versioned stateful event sequences, fixed scenario/event inventory, operation/result/error coverage, expected result/error and complete per-event book snapshots |
| RND | M0.3 | Deterministic state-aware randomized event streams, frozen inputs, event-level result/error/digest/invariant checks and full checkpoints |
| TRACE | M0.3.5 / M0.5 | Machine-readable PROT/INV/REF catalogues, linked artefact validation, generated-index consistency and executable invariant corruption cases |

| Submilestone | Activity | Required deliverable / exit condition | Current status |
|---|---|---|---|
| M0.1 | Golden test-vector specification | Versioned logical event schema, field/validity rules, canonical serialization definition, vector naming and expected-result format | **Passed — contract accepted**: the 465-bit/59-byte field layout and offsets were cross-checked against Protocol §9.3; all six operation rules, metadata domains, runtime-session equality, canonical serialization and sequence-gap policy are traceable; eight PROT-001 examples pass schema, independent oracle and semantic serializer; PROT-011 covers 30 event-specific rejects; PROT-013 covers 89 PROT instances plus seven NT negative inputs, each checked for its intended schema rule; the documented REPLACE inequality remains enforced by semantic validators |
| M0.2 | Python test-vector generator and protocol reference checks | Repeatable event construction/validation, canonical serialization, versioned positive/negative vectors, field-by-field width/type checks and reference representations for staging/AXI/batches/session rules | **Passed — accepted**: the deterministic 60-object normalized-event-profile corpus (10 per operation), byte-for-byte regeneration, JSON Schema/oracle/production-serializer agreement, 12 field max/offset checks, 48 malformed type/range checks, 12 missing-field checks, three reserved-zero checks, timestamp/padding checks, unique vector IDs, monotonic source sequence with permitted gaps and six invalid generator-argument cases all pass. The clean commit-bound six-suite M0.2 acceptance run is historical; the current runner has eight suites. The M0.2 source and its separate acceptance evidence commit are recorded in `verification/reports/evidence/m0_regression.log` and the Git history. |
| M0.3 | Independent Python reference model | Independent book state, six event operations, invariants, semantic vectors and deterministic randomized sequence tests; complete according to Section 4.2.2 | **Passed — Python verification layer accepted**: independent model, 78 directed tests, four semantic vectors/30 checkpoints, RND deterministic replay (11,100 events/12 full snapshots), REF-001..REF-015 review and commit-bound eight-suite evidence are complete |
| M0.4 | C/SystemVerilog shared interface definitions | Shared constants, field offsets/widths, event encodings and framing definitions; consistency checks against the authoritative protocol document | **Planned** |
| M0.5 | Automated verification infrastructure | Repeatable test runner, suite organization, deterministic inputs, result/evidence capture and regression procedure | **Core implemented — acceptance review open**: registry-driven runner invokes GV/GEN/NT/PROT/REF/SEM/RND/TRACE, applies per-suite timeouts, distinguishes PASS/FAIL/BLOCKED/NOT RUN, preserves child-runner logs, and records Git/source provenance; clean commit-bound repeatability and report stability still require review |

### M0.1 — Golden test-vector specification

Acceptance requires:

- The 465-bit logical event and 59-byte canonical representation are specified without ambiguity.
- Field widths, byte order, required/unused fields, event types and validity rules are traceable to `market_data_protocol.md`.
- Golden-vector file format, versioning, naming and expected-output conventions are documented.
- At least one reviewed valid vector exists for every supported normalized-event type.
- Invalid and boundary-value vector categories are identified.

### M0.2 — Python test-vector generator

Acceptance requires:

- The generator creates deterministic normalized events from explicit inputs.
- Canonical serialization matches hand-calculated golden outputs.
- Negative tests reject invalid field values and malformed representations as specified.
- Seven canonical padding bits and unused/reserved fields are covered by explicit checks.
- A run records the generator revision, vector version and test results.

Current M0.2 implementation evidence (host-side only):

- `verification/python/vector_generation/generate_m02_vectors.py` generates the checked-in `M02-NORMALIZED-EVENT-V1` corpus using a SHA-256 counter derivation algorithm. The default seed is `20261214`; the corpus contains 60 standalone normalized-event-profile-valid objects, ten for each supported operation. It is not a stateful book-transition corpus: active-order existence, quantity-versus-remaining checks and other evolving-book preconditions belong to M0.3.
- The generator records its semantic version, source SHA-256, algorithm, seed, normalized-event schema version, ABI width, byte length, padding and operation counts. `--check` regenerates in memory and requires byte-for-byte identity with the checked-in JSON artifact.
- `run_m02_vector_checks.py` validates each generated event against the Draft 2020-12 schema, independent protocol oracle and production semantic serializer; it compares canonical bytes from both serialization paths with the stored expected image.
- The GEN suite also checks all twelve field maximum offsets, negative/overflow/Boolean/float rejection for every field, missing-field rejection for every field, all three reserved-zero fields, the 48-bit source timestamp boundary and a non-zero padding-bit mutation.
- Existing PROT-004 through PROT-008 remain the Python reference checks for AXI lane mapping, staging slots, batch framing, backpressure and session behaviour. They are not RTL/DMA verification.
- M0.2 is passed and accepted. The clean commit-bound six-suite M0.2 acceptance run records the source revision as Git HEAD and a clean pre-run working tree; its refreshed evidence is committed separately. The evidence is host-side only and does not establish RTL or board-level correctness.

### M0.3 — Independent Python reference model

Acceptance requires:

- M0.3.1–M0.3.6 are passed and accepted at the Python verification layer, including the directed reference model, semantic vectors, deterministic randomized replay, machine-readable PROT/INV/REF traceability and clean commit-bound eight-suite evidence.
- The model represents active orders, price levels, FIFO priority, best bid, best ask and spread.
- All six displayed-book operations have directed tests, including invalid and boundary cases.
- Raw non-book ITCH messages are sequence-accounted and skipped by the ARM/feed layer; that parser/feed behaviour is outside the M0.3 order-book oracle. The reference model preserves normalized source-sequence metadata and accepts increasing sequence values with gaps after filtering; unsupported normalized codes are rejected.
- Model invariants run after each event in directed and randomized sequences.
- Semantic vectors include expected state after each event or explicitly defined checkpoint.
- Randomized failures can be reproduced from a recorded seed and exact input sequence.

### M0.4 — C/SystemVerilog shared interface definitions

Acceptance requires:

- C and SystemVerilog definitions agree with the authoritative normalized-event and stream contracts.
- Event type encodings, field widths/offsets, padding, byte/bit ordering, session identifier width and stream constants are checked for consistency.
- Definitions are versioned and any generated files identify their source or generation process.
- A consistency test detects divergence between software and RTL definitions.

### M0.5 — Automated verification infrastructure

Acceptance requires:

- The required suites can be invoked repeatably using documented commands.
- Test inputs, versions, seeds and output evidence are recorded.
- The runner distinguishes passed, failed, blocked and not-run tests.
- Regression output is suitable for comparing runs and identifying changes.
- A documented procedure explains when dependent suites must be rerun after a contract or implementation change.

M0 is complete only when M0.1 through M0.5 meet their acceptance criteria. Until then, M0 remains open even if individual suites pass.

### M0 closeout and execution order

The current evidence supports the following execution order:

1. **M0.1 (Passed — host-side contract accepted):** field layout, six-operation validity matrix, Draft 2020-12 schema regression (PROT-013), configured-session API (PROT-008), metadata boundaries (PROT-012) and traceability (`m0_1_event_traceability.md`) are reviewed and accepted at the host-side specification/Python level.
2. **M0.2 (Passed — accepted):** deterministic generation, schema/oracle/serializer agreement, field/reserved/padding checks and clean commit-bound six-suite M0.2 evidence are complete. Preserve the committed evidence; rerun the acceptance process only when source changes require fresh evidence.
3. **M0.3 (accepted):** retain the 78-test reference model, four semantic vectors/30 checkpoints, RND corpus (11,100 events/12 complete snapshots), reviewed PROT/INV/REF catalogues and commit-bound eight-suite evidence. Reopen M0.3 only if a later contract or implementation change invalidates its evidence.
4. **Next, complete M0.4:** define and consistency-check the C/SystemVerilog ABI definitions against the approved protocol contract.
5. **Close M0.5 separately:** validate the registry-driven eight-suite runner in the working Git repository; confirm PASS/FAIL/BLOCKED/NOT RUN handling, timeout and evidence ownership, then capture a clean commit-bound run. M0.5 is infrastructure around the tests; it is not a replacement for the tests themselves.

Do not start M1/M2 hardware acceptance by relabelling Python reference results as hardware results. The Python checks are the expected-behaviour foundation; RTL simulation and board acceptance are separate later gates.

M0 is complete only when M0.1 through M0.5 meet their acceptance criteria. Until then, M0 remains open even if individual suites pass.

### M0 regression command

Run all eight active host-side Python suites (GV, GEN, NT, PROT, REF, SEM, RND and TRACE) from the repository root with:

```bash
python3 verification/python/run_m0_regression.py
```

The registry-driven runner records the UTC timestamp, Python executable/version, platform, Git HEAD and working-tree state, tracked-diff and untracked-content hashes, source/design/vector manifest digest, suite exit codes, per-suite evidence hashes and a combined log. Each suite has a timeout. Native child-runner evidence is preserved rather than overwritten. With `--only`, omitted active suites are recorded as NOT RUN and the overall result is PARTIAL. When run from a source export without `.git`, Git provenance is explicitly unavailable; do not treat that run as commit-bound evidence.

## 8.2 M1 — PS/PL Control and DMA Bring-Up

- ARM reads identity/ABI/capability registers and confirms expected version.
- Configuration and initialization handshake completes with verified status.
- Known-pattern MM2S transfer reaches PL without data corruption.
- DMA buffer ownership and cache policy are demonstrated for the actual memory configuration.
- No order-book functionality is claimed merely because this milestone passes.

## 8.3 M2 — Normalized Event Framing

- Serializer vectors match byte-for-byte.
- 64-byte slots are converted into exact two-beat event frames.
- Per-event `TKEEP`/`TLAST` are correct across multiple slots and batch boundaries.
- Backpressure does not change or drop an unaccepted beat.

## 8.4 M3 — Single-Event Functional Book

- All six book operations pass directed tests.
- Unit-level data structures and invariants pass.
- Reference-model comparison passes at retired-event checkpoints.
- Invalid inputs do not publish partial state.

## 8.5 M4 — Multi-Event Pipeline

- Forwarding, reservation and event-level publication tests pass.
- Out-of-order allowed DDR responses do not break ordered publication/retirement.
- Queue/buffer pressure causes safe stalls, not loss or corruption.
- Event-tag/epoch handling passes the declared rollover protocol.

## 8.6 M5 — Integrated Functional System

- Full PC-to-ARM-to-DMA-to-PL test path passes on the board.
- Progress/status snapshots agree with test event ranges.
- Reset, DMA error and fault recovery tests complete without unsafe buffer/transaction reuse.
- All discrepancies against the Python model are resolved or explicitly waived with rationale.

## 8.7 M6 — Live Feed Extension

- Feed-wide sequence handling is verified before instrument filtering.
- Directory updates, supported ITCH mapping, duplicate/gap handling and recovery tests pass using a controlled test feed/service.
- The selected software runtime/network stack is documented and its limits measured.
- Live `BOOK_VALID` is asserted only after a trusted starting state and continuous event application.

Trade-statistics, Match Number ledger, reversal processing and trade-contribution reporting are outside this project's roadmap. S2MM is relevant only if a book-progress/diagnostic reporting path is selected and specified; it does not imply trade-statistics functionality.

---

# 9. Coverage and Completion Reporting

## 9.1 Functional Coverage

Track at least:

- Every one of the six supported normalized book-event types and required field-validity combinations exercised.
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
- Reference-model invalid-event atomicity and invariant checks after every event.
- Six-operation book semantics and rejection of unsupported normalized event codes.

Coverage closure is not only a percentage. Every required corner case must either be exercised or marked not applicable with a reason. Script execution counts must not be used as a substitute for requirement-level coverage.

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

The [Performance Report](../performance/performance_report.md) is the authority for measured performance values. Its current version defines the measurement framework and reports no measured hardware results. This verification plan describes verification procedures, not performance results.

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
| VP-09 | Optional bulk status-output ABI | Define only if a concrete non-trade status/report requirement needs S2MM |
| VP-10 | Snapshot/replay service and live feed recovery details | Confirm provider/service specifications before live-feed recovery acceptance |
| VP-11 | Counter widths, saturation and benchmark clear policy | Freeze in interface/performance specifications |
| VP-12 | Exact board acceptance test procedures and result archive | Define with the first integrated Arty Z7-20 build |
| VP-13 | `SPREAD` representation and overflow policy | Resolve IF-16 in `arm_fpga_interface.md`, then add boundary/crossed-book tests before treating register `0x1DC` as a frozen ABI field |

---

# References and Related Documents

1. `system_requirements.md` v0.11 — scope, functional requirements, recovery and provisional performance objectives.
2. `market_data_protocol.md` v1.3 — ITCH/MoldUDP64 semantics, normalized event fields, canonical serialization and stream framing.
3. `hardware_architecture.md` v0.10 — Zynq PS/PL topology, AXI/DMA, DDR3, clocks and reset.
4. `software_architecture.md` v0.6 — ARM software modules, runtime proposals, feed processing, staging and DMA ownership.
5. `data_flow.md` v0.7 — end-to-end event movement, operating modes, backpressure and recovery lifecycle.
6. `order_book_design.md` v0.7 — PL records, data structures, event operations, forwarding, publication/retirement and structural invariants.
7. `arm_fpga_interface.md` v0.5 — proposed register ABI, buffer ownership, snapshots, interrupts and reset handshakes.

---

**End of document — Version 0.22**
