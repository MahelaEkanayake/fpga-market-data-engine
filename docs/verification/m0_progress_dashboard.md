# M0 — Roadmap and Progress Dashboard

**Project:** FPGA-Accelerated Real-Time Financial Market-Data Processing Engine  
**Document:** `m0_progress_dashboard.md`  
**Version:** 1.0  
**Status:** M0 roadmap, progress audit and next-task authority  
**Platform:** Digilent Arty Z7-20 / Zynq-7020  
**Baseline date:** 11 December 2026  
**Purpose:** One authoritative view of M0 scope, evidence, remaining work and the next development sequence.

---

## 1. What M0 is for

M0 establishes the software-side contracts and verification foundation before relying on FPGA hardware. It must produce:

1. A reviewed definition of normalized events and their expected representations.
2. Python tools that generate, validate and serialize those events.
3. An independent Python oracle that predicts order-book state after event sequences.
4. Consistent C and SystemVerilog definitions of the hardware/software interface.
5. A repeatable regression process that records results and evidence.

M0 does **not** prove that the RTL, AXI DMA path or physical board works. Those are later verification gates.

## 2. The authoritative M0 map

| Milestone | Purpose | Main deliverables | Exit condition |
|---|---|---|---|
| **M0.1 — Golden test-vector specification** | Define what an event is and what the correct outputs look like | Versioned event schema; field widths and validity rules; supported event inventory; canonical 59-byte format; expected golden images; vector naming/version rules | A reviewed vector set covers every supported event category and relevant field/invalid/boundary rules; expected outputs are independently reviewable |
| **M0.2 — Python event and protocol tools** | Make the event contract executable | Event construction/validation; 59-byte serializer; negative-input checks; Python reference transforms for 64-byte slots, 256-bit AXI beats, batch framing and session rules | Deterministic Python tools pass golden, negative and reference-contract tests; known coverage gaps are closed and results are reproducible |
| **M0.3 — Independent Python order-book model** | Define the correct application behaviour after events are processed | Logical book state; FIFO and price-level behaviour; six displayed-book operations; trade-event separation; invariants; semantic event sequences | Directed and reproducible randomized sequences pass, with expected logical state recorded after each event |
| **M0.4 — Shared C/SystemVerilog interface definitions** | Prevent software/hardware contract drift | Shared event constants, field definitions, widths/offsets, flags, framing and session definitions; consistency checks | C and SystemVerilog definitions agree with the approved protocol and automated checks detect divergence |
| **M0.5 — Automated verification infrastructure** | Make all M0 checks repeatable and auditable | Unified runner; suite registry; pass/fail/blocked/not-run status; seed and revision capture; logs and hashes; regression instructions | One documented workflow runs the M0 suites and produces reproducible evidence and a useful summary |

### Important naming rule

`M0.1`–`M0.5` are development milestones. `GV`, `NT`, `PROT` and `REF` are test-suite identifiers. They are not interchangeable.

## 3. Current progress audit

Status labels mean:

- **Core implemented:** the main artefact or test path exists and has run, but the full milestone acceptance criteria are not yet satisfied.
- **In progress — closeout:** most contract work exists; a defined set of review/coverage items remains.
- **Planned:** no implementation or passing test evidence has been presented in the current project audit.

| Milestone | Current status | Evidence we have | What remains |
|---|---|---|---|
| **M0.1** | **In progress — closeout** | The 465-bit logical event, 59-byte canonical image and field-width table are documented. PROT-001 has ten valid examples covering ADD BUY/SELL, CANCEL, DELETE, EXECUTE, EXECUTE_WITH_PRICE printable/non-printable, REPLACE, TRADE and TRADE_REVERSAL. | Confirm the supported-event inventory against the authoritative protocol; freeze/review the JSON vector schema, naming/version policy and field-by-field validity/unused-field traceability. |
| **M0.2** | **Core operational; acceptance still open** | Python serializer and input-validation regression: GV 7/7 and NT 7/7. PROT 8/8 scripts passed; PROT-002 matched 11 canonical 59-byte images. PROT-003–008 contain Python reference checks for padding, AXI mapping, staging, batching, backpressure and session rules. | Close field-by-field boundary and unused/reserved-field coverage. Confirm deterministic generation from versioned input fixtures. Preserve the distinction between Python reference checks and hardware implementation. |
| **M0.3** | **Planned — next active work package** | Order-book algorithms and design decisions have been discussed in the project work. | No executable independent reference model or `REF-*` regression results have been demonstrated in the current evidence set. Start at M0.3.1. |
| **M0.4** | **Planned** | The protocol and interface contracts provide inputs for these definitions. | Create shared C/SystemVerilog definitions and automated consistency checks. |
| **M0.5** | **In progress — partial infrastructure exists** | Separate GV/NT/PROT runners, a machine-readable suite registry (including REF as NOT RUN), and a unified M0 entry point exist. The unified runner records timestamp, Python environment, design/source/vector manifest hash, suite exit codes, combined log, and Git HEAD/working-tree state when Git metadata is available. The exported audit archive has no `.git`, so its run is not commit-bound. | Complete regression automation acceptance, including formal handling of missing prerequisites and deterministic clean commit-bound evidence runs from the working Git repository. |

**Overall M0 status: OPEN.** M0.1 and M0.2 have significant progress; M0.3 and M0.4 are not yet closed; M0.5 is partially implemented. Passing individual scripts does not close M0.

## 4. What the current regression results mean

| Suite | Reported unit | Result | What it proves |
|---|---|---:|---|
| GV-001–GV-007 | Golden vectors | 7/7 passed | Supplied normalized-event inputs serialize to expected canonical bytes |
| NT-001–NT-007 | Negative cases | 7/7 passed | Selected malformed/out-of-range inputs raise the expected exceptions |
| PROT-001–PROT-008 | Test scripts | 8/8 passed | Supplied Python protocol/reference checks pass |

The recorded Python verification baseline contains **22 reported suite entries** across mixed units (7 golden vectors, 7 negative cases and 8 scripts). This is not a count of every assertion or semantic requirement.

### Unified M0 regression run

Run timestamp (UTC): `2026-12-11T14:30:52+00:00`

Overall active-suite result: **PASSED**

| Suite | Result | Exit code |
|---|---|---:|
| GV | PASS | 0 |
| NT | PASS | 0 |
| PROT | PASS | 0 |

Python: `3.14.4` (`/usr/bin/python3`)

Design/source/configuration/vector manifest SHA-256: `9ad585b3d58589dcd60ebee729e17b4496c4cf3929854331c31bc08136223dd8`

The input-manifest hash covers the documented design contracts, software, available RTL/testbench/Vivado/constraint sources, DOT diagrams, verification code, suite registry and vectors. It is not a whole-repository hash and excludes generated evidence.

Combined log: `verification/reports/evidence/m0_regression.log`

Combined log SHA-256: `1402a9e82ff4228b990300c4b9a5199f28b08d73ebd41478c81fe76fb93a388d`

Git provenance: HEAD `25e63c669634c53af6bedaff93c8b037280cfdd6`; working tree **dirty**; pre-run tracked-diff SHA-256 `72501c5bd3b4974db2a2e752dda7c5609f9659b9cec7487ab42e437bc2f89176`; pre-run untracked-content SHA-256 `e4fab4840da688a48e33340f8f0dba07226f5002a8fbcb75ae21c1de5f27d8d9`.

Registered but not active: REF — NOT RUN (the independent order-book reference model is not implemented yet).

### PROT ownership and interpretation

| Tests | M0 ownership | Current interpretation |
|---|---|---|
| PROT-001 | M0.1/M0.2 | Ten valid event-category examples accepted by the Python path; does not exhaust every semantic field combination |
| PROT-002 | M0.1/M0.2 | Eleven canonical 59-byte images matched byte-for-byte |
| PROT-003 | M0.1/M0.2 | Canonical padding and selected reserved-flag mutations checked by Python reference logic |
| PROT-004 | M0.2 reference-contract work | Python reference two-beat AXI mapping; no RTL stream adapter proven |
| PROT-005 | M0.2 reference-contract work | Python reference staging-slot mapping; no PL adapter proven |
| PROT-006 | M0.2 reference-contract work | Python reference batch framing; no actual DMA transfer path proven |
| PROT-007 | M0.2 reference-contract work | Python handshake model; no RTL backpressure behaviour proven |
| PROT-008 | M0.2 reference-contract work | Python session rule; no hardware session check proven |

The earlier “PROT-001 not demonstrated” status is superseded by the execution log showing ten accepted and serialized examples. The remaining issue is completeness of field-validity coverage, not absence of event-category examples.

## 5. What M0.3 specifically means

M0.3 is **not** another serializer suite and is **not** a Python model of AXI framing. It is an independent software model of the displayed order book.

The model must consume normalized logical events and predict logical book state. A minimum logical snapshot should include:

- Active order IDs, side, price and remaining quantity.
- Price levels and FIFO order IDs at each level.
- Derived aggregate quantity and order count for each level.
- Sorted BUY and SELL levels.
- Best bid, best ask and spread, including empty-side behaviour.
- Event outcome and rejection reason where applicable.

The Python model should use simple independent structures (for example, dictionaries and FIFO lists). It must not copy the RTL hash buckets, pointer encoding, linked-list layout or forwarding implementation as its only oracle.

### M0.3 development steps

| Step | Work | Completion evidence |
|---|---|---|
| **M0.3.1** | Define the reference-model contract | Written contract for inputs, state, outputs, event semantics, invalid-event handling and snapshots |
| **M0.3.2** | Implement basic book state | Empty state, active orders, price levels, FIFO, aggregates and best prices tested |
| **M0.3.3** | Implement displayed-book events | Directed tests for ADD, EXECUTE, EXECUTE_WITH_PRICE, CANCEL, DELETE and REPLACE |
| **M0.3.4** | Separate trade-event handling | TRADE and TRADE_REVERSAL do not accidentally mutate displayed-book state; statistics behaviour only follows the separately approved contract |
| **M0.3.5** | Add model invariants | Invariant checker catches membership, FIFO, aggregate, sorting and best-price inconsistencies |
| **M0.3.6** | Create semantic vectors | Expected state after every event, invalid cases and deterministic randomized sequences with saved seed/input |

The planned `REF-001`–`REF-015` catalogue in `verification_plan.md` is the acceptance checklist for this work. These tests are not passed until executable tests and run evidence exist.

## 6. Next direction: do not restart; close and advance

### Gate 1 — Close M0.1 (contract and vectors)

1. Verify the event inventory in `market_data_protocol.md` against the ten PROT-001 examples.
2. Freeze the vector JSON schema, version field, filenames and expected-output convention.
3. Build a traceability matrix: event type → required fields → forbidden/unused fields → boundary cases → vectors.

### Gate 2 — Close M0.2 (Python event tools)

1. Keep the passing GV, NT and PROT tests; do not rewrite or duplicate them.
2. Add only missing field-width, per-event validity, unused-field and reserved-bit cases.
3. Run all existing and added tests from a clean, documented command.
4. Record repository HEAD before execution, tool version, vector-set version, result summary and log hashes.

### Gate 3 — Start M0.3.1 (reference-model contract)

Write the contract before writing the implementation. Agree on:

- Input: normalized logical event, not serialized bytes as the only interface.
- Initial state: empty book and reset/session context.
- Output: accepted/rejected/fatal result, reason and logical state snapshot.
- Atomicity: a rejected semantic event does not partially change the committed book.
- FIFO: order priority is preserved at each `(side, price)` level.
- Comparison point: after event application/retirement, not DMA completion.
- Trade separation: trade events and statistics do not get mixed into displayed-book state.

Then proceed M0.3.2 through M0.3.6 in order.

## 7. Later hardware journey (after M0)

| Later milestone | Main objective |
|---|---|
| **M1 — PS/PL control and DMA bring-up** | Establish processor-to-programmable-logic control, register access and a known-pattern DMA transfer |
| **M2 — RTL normalized-event framing** | Implement and verify the actual 64-byte slot adapter and two-beat AXI4-Stream framing, including backpressure |
| **M3 — Single-event functional book** | Implement the six displayed-book operations in RTL and compare against the Python reference model |
| **M4 — Multi-event pipeline** | Verify reservation, forwarding, memory ordering, publication and retirement |
| **M5 — Integrated functional system** | Verify the full PC-to-ARM-to-DMA-to-PL flow on the board |
| **M6 — Live-feed extension** | Add MoldUDP64/ITCH sequence handling, instrument filtering and recovery |

A Python reference check is evidence for the expected contract. It is not proof that the RTL or board conforms to that contract.

---

## 8. Current next development task

**Current next task: M0.3.1 — Define the independent Python order-book reference-model contract in `software/reference_engine/`.**
