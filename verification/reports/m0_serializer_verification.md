# M0 — Serializer and Input Validation Verification Report

**Project:** FPGA-Accelerated Real-Time Financial Market-Data Processing Engine
**Document:** `m0_serializer_verification.md`
**Version:** 0.9
**Status:** Detailed Python serializer, input-validation and protocol-reference results; latest execution evidence is maintained by the regression runners. RTL, DMA integration and board-level verification remain pending.
**Verification date:** 15 December 2026
**Target platform:** Digilent Arty Z7-20 / Zynq-7020
**Host environment and Python version:** Recorded in each run-specific evidence log.

---

## 1. Purpose

This report records the normalized-event input-path verification groups GV, GEN, NT and PROT. The M0.2 acceptance record remains historical and must be distinguished from the current eight-suite M0 regression. The reference-model (REF), semantic-vector (SEM), deterministic randomized replay (RND) and machine-readable traceability (TRACE) suites are reported in their native logs under `verification/reports/evidence/` and in `docs/verification/m0_progress_dashboard.md`.

- **Golden-vector regression (GV):** checks whether supplied golden test events are serialized into the expected bytes.
- **Generated-vector regression (GEN):** checks deterministic versioned event generation, schema/oracle/serializer agreement and field/profile boundaries.
- **Negative-test regression (NT):** checks whether malformed or out-of-range inputs are rejected.
- **Protocol regression (PROT):** checks the normalized-event representation, staging, AXI4-Stream mapping, batch framing, reference backpressure behaviour and stream-session rules.

The report distinguishes results demonstrated by Python tests from work that still requires RTL simulation, DMA integration testing or physical-board testing. A passing Python reference test does not by itself prove that the FPGA implementation behaves correctly. The current eight-suite host-side regression is recorded in `verification/reports/evidence/m0_regression.log`; native suite details are recorded in their respective evidence logs. Sections 5–7 detail GV, NT and PROT; Section 8 summarizes all eight active suites in their own non-additive evidence units. RND and TRACE are additional verification layers and do not replace REF or SEM.

This is the detailed execution report. The M0 milestone roadmap and current progress are maintained separately in `docs/verification/m0_progress_dashboard.md`.

## 2. M0 Verification Overview

### 2.1 What is being verified?

The ARM-side software produces a normalized event for the FPGA processing pipeline. The event contains fixed-width fields, such as the event type, order reference number, side, price, quantity, feed sequence number and internal stream session ID.

The low-level serializer converts field-width-valid input into a defined byte representation. Semantic event acceptance is a separate gate: `validate_and_serialize_event()` first applies the six-operation profile and then serializes. The transport path must stage only events that have passed semantic validation.

The tests in this report check the software serializer and Python reference rules for that input path. They do not report results from an RTL simulation or an Arty Z7-20 board test.

### 2.2 Event size and byte representation

The normalized event has a logical width of **465 bits**. Since a byte contains 8 bits, the event does not end on a byte boundary:

\[
465 / 8 = 58.125 \text{ bytes}
\]

The canonical serialized representation therefore occupies **59 bytes**:

\[
59 \times 8 = 472 \text{ bits}
\]

The difference is seven padding bits:

\[
472 - 465 = 7 \text{ padding bits}
\]

Those seven bits complete the final byte; they are not additional event fields.

| Normalized-event field | Width |
|---|---:|
| Event Type | 8 bits |
| Order Reference Number | 64 bits |
| New Order Reference Number | 64 bits |
| Side | 1 bit |
| Price | 32 bits |
| Quantity | 32 bits |
| Execution Price | 32 bits |
| Match Number | 64 bits |
| Event Flags | 8 bits |
| Feed Sequence Number | 64 bits |
| Exchange Timestamp | 64 bits |
| Internal Stream Session ID | 32 bits |
| **Total logical width** | **465 bits** |

### 2.3 Canonical event, staging slot and AXI beats

Three sizes appear in this interface and must not be confused:

| Representation | Size | Purpose |
|---|---:|---|
| Logical normalized event | 465 bits | Fixed-width event fields before byte packing |
| Canonical serialized event | 59 bytes | Byte representation produced by the serializer; includes 7 final padding bits |
| Staging slot | 64 bytes | Memory slot containing the 59-byte canonical event followed by 5 zero-padding bytes |

The 64-byte staging slot is a memory-layout convention. Its five trailing zero bytes are not part of the 59-byte canonical event.

The FPGA-facing AXI4-Stream data width is 256 bits, or 32 byte lanes. One 59-byte canonical event is therefore presented in two beats:

| AXI4-Stream beat | Valid event bytes | `TKEEP` | `TLAST` |
|---|---:|---:|---:|
| Beat 0 | Bytes 0–31 (32 bytes) | `0xFFFFFFFF` | `0` |
| Beat 1 | Bytes 32–58 (27 bytes) | `0x07FFFFFF` | `1` |

Byte lane 0 carries the first serialized byte. In the second beat, byte lanes 0–26 are valid; lanes 27–31 are not valid event bytes. `TLAST` marks the end of each event, not necessarily the end of a DMA batch.

### 2.4 What the regression groups mean

| Group | Main question | What a passing result means |
|---|---|---|
| GV | Does the serializer produce the expected bytes for supplied valid vectors? | Python serializer output matches the golden bytes. |
| GEN | Does deterministic generation reproduce the versioned normalized-event corpus and field/profile checks? | The 60-object corpus regenerates byte-for-byte and independent/schema/production checks agree. |
| NT | Does the serializer reject supplied invalid values? | The expected Python validation failure occurs for each negative case. |
| PROT | Do Python protocol/reference checks match the event, staging and stream rules? | The 13 protocol scripts pass; RTL and hardware behaviour remains to be verified. |
| REF | Does the independent order-book model implement the six book operations and directed requirements? | The 77 directed Python model tests pass. |
| SEM | Do fixed stateful event sequences produce the complete expected state after every event? | Four versioned semantic scenarios and 30 checkpoints pass. |
| RND | Does the deterministic generator/replayer reproduce its saved stateful sequences? | Three fixed streams (11,100 events) pass per-event and 12 full-snapshot checks. |
| TRACE | Are PROT/INV/REF identifiers connected to valid implementation and executable evidence? | All 48 catalogue entries and 20 declarative invariant cases pass traceability checks. |

---

## 3. Historical Git Revision Records

The following revisions and metadata were obtained from the repository's Git history for the original committed suite-introduction baseline. These historical rows do not claim the exact Git state of later package or working-tree runs. The latest run provenance is recorded independently by `verification/python/run_m0_regression.py` when the repository-local `.git` metadata is available.

| Regression suite | Recorded Git revision | Commit date | Commit subject |
|---|---|---|---|
| GV-001 to GV-007 | `3c2ccf5dea330247a2d669eb2211f188e9c89967` | 10 December 2026, 14:04:42 +05:30 | `test: add negative serializer regression suites` |
| NT-001 to NT-007 | `3c2ccf5dea330247a2d669eb2211f188e9c89967` | 10 December 2026, 14:04:42 +05:30 | `test: add negative serializer regression suites` |
| PROT-001 to PROT-008 | `281f6f0976e610e8d84b01f0e346d6b39ef7a7c8` | 11 December 2026, 11:34:39 +05:30 | `test(protocol): add PROT-001 to PROT-008 regression suite` |

### 3.1 PROT revision provenance

The PROT execution log records the test execution time as `2026-12-11T05:58:46Z`. The protocol-suite commit was created at `2026-12-11T06:04:39Z`, which is **5 minutes and 53 seconds after** the recorded test execution time.

The full PROT commit hash above identifies the committed version containing the protocol test suite. However, the execution log did not capture `git rev-parse HEAD` at test time. Therefore, the available evidence cannot prove that this exact commit was checked out when the tests ran. The tests may have been run from the working tree immediately before those changes were committed.

The GV/NT revision is the baseline revision recorded for those regression results. The evidence retained for those runs does not provide a separate execution-time `HEAD` capture in this report.

---

## 4. Verification Environment

| Item | Configuration |
|---|---|
| Operating system | Recorded per execution in the evidence log |
| Python | Recorded per execution in the evidence log |
| Serializer | `software/python/event_serializer.py` |
| Golden-vector runner | `verification/python/golden_vector_tests/run_golden_vectors.py` |
| Negative-test runner | `verification/python/negative_tests/run_negative_test_vectors.py` |
| Protocol regression runner | `verification/python/protocol_tests/run_all_prot_tests.py` |
| Original protocol regression execution | 11 December 2026, 05:58:46 UTC (historical run; latest run is recorded in §7) |

---

## 5. Golden-Vector Regression (GV)

### 5.1 Objective

The golden-vector regression checks the low-level Python bit-layout serializer: it converts field-width-valid inputs, including deliberately non-semantic bit patterns, into the expected 59-byte canonical event images. Semantic acceptance is checked separately by PROT and the six-operation validator.

A golden vector contains a predetermined input and its expected serialized output. The test serializes the input and compares the generated bytes with the expected bytes. A byte-for-byte match passes; a mismatch fails.

### 5.2 Test cases

| Test ID | Test objective | Result |
|---|---|---|
| GV-001 | Baseline ADD-shaped bit pattern with remaining fields set to zero | PASS — low-level bit-layout serializer |
| GV-002 | Mixed bit patterns across Side, Price and Quantity | PASS — low-level bit-layout serializer |
| GV-003 | 64-bit Order Reference Number serialization | PASS — low-level bit-layout serializer |
| GV-004 | Internal Stream Session ID and final-byte padding | PASS — low-level bit-layout serializer |
| GV-005 | Multiple non-zero fields in a single event | PASS — low-level bit-layout serializer |
| GV-006 | Maximum representable values across all fields | PASS — low-level bit-layout serializer |
| GV-007 | Mixed bit patterns across normalized-event fields | PASS — low-level bit-layout serializer |

**GV-006 note:** This is a serializer boundary test. Its maximum-value field combination is not intended to represent a semantically valid exchange event.

### 5.3 Execution

```bash
python3 verification/python/golden_vector_tests/run_golden_vectors.py
```

### 5.4 Results

| Metric | Observed result |
|---|---:|
| Logical payload width | 465 bits |
| Expected serialized length | 59 bytes |
| Golden vectors | 7 |
| Passed | 7 |
| Failed | 0 |

**Overall result: PASS**

All seven supplied golden vectors produced the expected 59-byte serialized output. These cases prove field concatenation, field offsets, byte order and padding; they do not establish event-semantic validity. Semantic acceptance is tested separately by PROT-001 and PROT-009/PROT-010/PROT-011/PROT-012; PROT-013 adds schema-level fixture validation.

### 5.5 Git revision and evidence

**Historical baseline Git revision:**

`3c2ccf5dea330247a2d669eb2211f188e9c89967`

**Execution log:**

`verification/reports/evidence/golden_vectors.log`

**SHA-256:**

`55bc5227136bce7f9e2061a90d289d802b6a23d0854c21f92097d13e35b59f38`

This hash identifies the refreshed package-snapshot evidence log. It is not asserted to have been generated from the historical Git revision above. The source export used for that historical run had no `.git` metadata; the current repository release procedure preserves `.git/` as documented in `PACKAGE_MANIFEST.md`.

---

## 6. Negative-Test Regression (NT)

### 6.1 Objective

The negative-test regression checks whether the Python event serializer rejects malformed inputs rather than silently accepting, truncating or incorrectly packing them.

The tests cover values outside a field's permitted width, negative values, unsupported data types and missing required fields. The corresponding PROT-013 schema fixtures now use otherwise-valid ADD-shaped inputs with one targeted invalid property; PROT-013 checks the expected JSON Schema validator and property rather than treating any rejection as sufficient. NT-005/NT-006 must produce the `type` error for `event_type` (their companion `enum` error is explicitly allowed), and NT-007 must produce the `required` error naming `internal_stream_session_id`.

### 6.2 Test cases

| Test ID | Invalid input | Expected exception | Result |
|---|---|---|---|
| NT-001 | Event Type exceeds 8-bit width | `ValueError` | PASS — Python serializer |
| NT-002 | Negative Event Type | `ValueError` | PASS — Python serializer |
| NT-003 | Side exceeds 1-bit width | `ValueError` | PASS — Python serializer |
| NT-004 | Order Reference Number exceeds 64-bit width | `ValueError` | PASS — Python serializer |
| NT-005 | Floating-point field value | `TypeError` | PASS — Python serializer |
| NT-006 | Boolean field value | `TypeError` | PASS — Python serializer |
| NT-007 | Required field missing | `KeyError` | PASS — Python serializer |

### 6.3 Execution

```bash
python3 verification/python/negative_tests/run_negative_test_vectors.py
```

### 6.4 Results

| Metric | Observed result |
|---|---:|
| Negative test cases | 7 |
| Passed | 7 |
| Failed | 0 |

**Overall result: PASS**

All seven negative tests produced the expected exception types.

### 6.5 Git revision and evidence

**Historical baseline Git revision:**

`3c2ccf5dea330247a2d669eb2211f188e9c89967`

**Execution log:**

`verification/reports/evidence/negative_tests.log`

**SHA-256:**

`0666253c5c6b9e300aee5fe8b6ed2d9556db163623b4f2891de6b81c2f46a6d1`

This hash identifies the refreshed package-snapshot evidence log. It is not asserted to have been generated from the historical Git revision above. The source export used for that historical run had no `.git` metadata; the current repository release procedure preserves `.git/` as documented in `PACKAGE_MANIFEST.md`.

---

## 7. Protocol Regression (PROT-001 to PROT-013)

### 7.1 Objective and scope

The protocol regression exercises thirteen Python test scripts covering the six-operation normalized-event contract, event-specific negative vectors, reference transport rules and automated Draft 2020-12 schema regression. PROT-013 validates all 89 normalized-event instances discovered in the PROT fixture set and separately checks the seven NT negative inputs against the schema, including the missing-field, float and Boolean cases.

The suite checks logical event examples, event-specific invalid-field combinations, canonical serialization, padding and reserved fields, AXI4-Stream reference mapping, 64-byte staging slots, DMA batch framing, reference backpressure behaviour, configured session validation, and metadata boundary/field-preservation behaviour.

**Scope limitation:** These are Python serializer and reference/checking-model results. They do not establish that the corresponding RTL, AXI DMA path or physical FPGA interface behaves correctly.

### 7.2 Test cases and results

| Test ID | What is checked | Recorded result |
|---|---|---|
| PROT-001 | Eight valid book-only normalized-event examples are accepted and serialized: ADD BUY, ADD SELL, CANCEL, DELETE, EXECUTE, EXECUTE_WITH_PRICE variants and REPLACE. Codes 0x07 and 0x08 are covered as unsupported-code negative cases in PROT-009. | PASS — Python |
| PROT-002 | Nine canonical serialization golden vectors match the expected output byte-for-byte; each output is 59 bytes. | PASS — Python |
| PROT-003 | Canonical seven-bit padding is checked; a non-zero padding mutation is rejected by the Python reference checker. Reserved-zero event fields are covered by PROT-010/011. | PASS — Python reference |
| PROT-004 | Two-beat AXI4-Stream reference mapping, byte-lane order, `TKEEP` and per-event `TLAST` match the expected reference. | PASS — Python reference |
| PROT-005 | Three valid six-operation 64-byte staging slots match the expected layout; a non-zero slot-padding mutation is rejected. | PASS — Python reference |
| PROT-006 | Three batches and six valid six-operation staging slots are checked; the reference `TLAST` sequence is verified per event. | PASS — Python reference |
| PROT-007 | The Python reference handshake model accepts two beats in order under the reported 40 `TREADY` cycles. | PASS — Python reference |
| PROT-008 | Two active-session events are applied through `OrderBook(expected_session_id=...)`; stale/future sessions return `SESSION_MISMATCH` and preserve the book snapshot. | PASS — Python reference |
| PROT-009 | Unsupported normalized event codes (including 0x07/0x08) are rejected by independent oracle and semantic serializer path. | PASS — Python |
| PROT-010 | Non-zero reserved fields, out-of-range source timestamps and unexpected object properties are rejected by the oracle and semantic serializer path. | PASS — Python |
| PROT-011 | Thirty event-specific negative vectors are rejected by the oracle and semantic serializer; the reference model rejects each without book mutation. | PASS — Python |
| PROT-012 | Six valid metadata endpoints, ten invalid metadata values, four invalid session configurations, filtered-sequence gaps and canonical field extraction are checked across the oracle, semantic serializer and reference model. | PASS — Python |
| PROT-013 | Draft 2020-12 schema meta-validation; 89 PROT normalized-event instances; seven otherwise-valid NT negative inputs with expected validator/property assertions (enum, maximum, type and required); explicit fixture-inventory guards; documented REPLACE inequality exception. | PASS — Python |

The result labels identify the verification level. In particular, **PASS — Python reference** does not mean that the corresponding hardware block has passed RTL simulation.

<!-- PROT_RUN_RESULTS_START -->
### 7.3 Latest execution record

The PROT runner updates this marked section after each execution. The detailed log is the execution evidence.

**Runner command:** `python3 verification/python/protocol_tests/run_all_prot_tests.py`

**Run timestamp (UTC):** `2026-12-15T08:09:34+00:00`

### 7.4 Latest results

| Test ID | Test objective | Result |
|---|---|---|
| PROT-001 | Logical normalized-event field contract | **PASS** |
| PROT-002 | Canonical 59-byte serializer | **PASS** |
| PROT-003 | Canonical seven-bit padding; reserved-zero event fields are PROT-010/011 | **PASS** |
| PROT-004 | 256-bit AXI4-Stream byte-lane mapping | **PASS** |
| PROT-005 | 64-byte DDR staging-slot reference checks | **PASS** |
| PROT-006 | DMA batch framing and per-event TLAST reference checks | **PASS** |
| PROT-007 | AXI stream backpressure reference model | **PASS** |
| PROT-008 | Configured OrderBook session API; active acceptance and atomic stale/future rejection | **PASS** |
| PROT-009 | Unsupported normalized event-code rejection (0x07/0x08 and unknown codes) | **PASS** |
| PROT-010 | Book-only reserved fields and 48-bit ITCH timestamp boundary | **PASS** |
| PROT-011 | Event-specific required/unused fields across all six operations; reject without book mutation | **PASS** |
| PROT-012 | Feed-sequence, ITCH timestamp and session-ID endpoints; invalid boundaries; canonical field extraction; configured-session API | **PASS** |
| PROT-013 | Draft 2020-12 schema regression for PROT events and NT-001..NT-007 with targeted validator/property assertions | **PASS** |

| Metric | Observed result |
|---|---:|
| Test scripts | 13 |
| Passed | 13 |
| Failed | 0 |
| Blocked | 0 |

**Overall result:** PASSED

### 7.5 Evidence and execution metadata

Execution log: `verification/reports/evidence/protocol_tests.log`

SHA-256: `41376ba9dc77121b7e32e5ebb16de6141f04fcf047fbd1504634c26e63646eaf`

Python version: `3.13.5`
Git HEAD: `8cf0a333753ff05dabc1c5a0b5a51640bce031b2`; pre-run working tree: **clean**
Source/design/vector manifest SHA-256: `f9c1ea1f925fddfeeea3371401bcea0f5ad6ee570b19d79649ab942112599634`
<!-- PROT_RUN_RESULTS_END -->

### 7.6 Verification limitations and outstanding work

The following items remain to be verified at the implementation level:

- **PROT-001:** The test confirms the supplied valid examples were accepted and serialized by the Python test path. It does not exhaustively test every possible semantic combination.
- **PROT-002:** The test compares the Python serializer output against the nine supplied canonical byte images. It does not test an RTL serializer.
- **PROT-003:** The recorded check covers canonical seven-bit padding and rejection of a non-zero pad-bit mutation using the Python reference checker. Reserved-zero event fields are covered separately by PROT-010/011. A DUT receiver hook or equivalent RTL test is still required to prove receiver-side padding rejection.
- **PROT-004:** The recorded mapping is a Python reference result. RTL AXI4-Stream data, byte lanes, `TKEEP`, `TLAST` and handshake timing still require simulation.
- **PROT-005:** The recorded staging-slot checks are Python reference checks. The actual PL staging adapter and its error/rejection behaviour still require implementation-level verification.
- **PROT-006:** The test checks reference batch and event-framing expectations. The actual AXI DMA transfer path and PL framing adapter remain to be verified.
- **PROT-007:** The test checks a Python reference handshake model. An RTL testbench must still prove that `TVALID`, `TDATA`, `TKEEP` and `TLAST` remain stable while `TVALID` is asserted and `TREADY` is deasserted.
- **PROT-008:** The test now exercises the configured Python `OrderBook(expected_session_id=...)` API, including active acceptance, stale/future rejection, no-mutation checks and the unconfigured mode. Hardware-side session validation remains to be verified.
- **PROT-009/010/011/012:** These tests exercise the independent Python protocol oracle and semantic acceptance API (`validate_and_serialize_event()`). PROT-011 and PROT-012 also exercise the Python order-book model for no-mutation and metadata-boundary behaviour. They do not prove that the RTL receiver rejects these conditions.
- **PROT-013:** This test meta-validates the Draft 2020-12 normalized-event JSON Schema and validates all discovered PROT normalized-event instances plus NT-001..NT-007 negative inputs against it. Each NT fixture is otherwise valid and must produce its expected validator/property error; NT-005 and NT-006 allow the expected companion enum error while requiring the `type` failure. The documented REPLACE old/new identifier inequality remains delegated to semantic validators. It is host-side schema evidence only and does not prove RTL receiver conformance.

Accordingly, the PROT suite has passed **at the Python protocol/reference level only**. It must not be interpreted as completion of RTL block/interface verification, subsystem verification, DMA integration or board-level verification.

---

## 8. Consolidated Regression Status

The counts below use the units reported by each runner: GV counts golden vectors, GEN counts generated normalized-event-profile records, NT counts negative cases, PROT counts scripts, REF counts directed model tests, SEM counts stateful vectors/checkpoints, RND counts replay events/checkpoints and TRACE counts catalogue entries/invariant cases. These units are not identical and must not be summed into a combined test total. Current results and run-specific provenance are recorded under `verification/reports/evidence/`; the latest clean Git checkout run is authoritative.

| Regression group | Reported unit | Count | Passed | Failed | Result |
|---|---|---:|---:|---:|---|
| Golden-vector regression (GV) | Golden vectors | 7 | 7 | 0 | PASS |
| Generated-vector regression (GEN) | Generated events | 60 | 60 | 0 | PASS |
| Negative-test regression (NT) | Negative test cases | 7 | 7 | 0 | PASS |
| Protocol regression (PROT) | Python test scripts | 13 | 13 | 0 | PASS |
| Reference-model regression (REF) | Directed model tests | 77 | 77 | 0 | PASS |
| Semantic order-book vectors (SEM) | Versioned vectors / event checkpoints | 4 / 30 | 4 / 30 | 0 | PASS |
| Deterministic randomized replay (RND) | Vectors / events / full snapshots | 3 / 11,100 / 12 | 3 / 11,100 / 12 | 0 | PASS |
| Verification-ID traceability (TRACE) | IDs / declarative invariant cases | 48 / 20 | 48 / 20 | 0 | PASS |

The table reports each of the eight active regression groups in its own evidence unit. The counts are not combined into a single test total and do not imply that all underlying assertions have been enumerated or that RTL, DMA integration or board-level verification has been completed.

## 9. Overall Conclusion

The recorded Python regression results are:

- **GV:** 7 of 7 supplied golden vectors passed.
- **GEN:** 60 of 60 deterministic generated normalized events passed; the field-boundary, reserved-zero, source-timestamp and padding checks passed.
- **NT:** 7 of 7 negative test cases passed.
- **PROT:** 13 of 13 Python protocol test scripts passed, including 30/30 event-specific negative cases in PROT-011, metadata boundary/field-extraction checks in PROT-012 and PROT-013 schema validation of 89 PROT events plus seven NT negative inputs with intended validator/property assertions.
- **REF:** 77 of 77 directed Python reference-model tests passed.
- **SEM:** Four versioned stateful semantic vectors and all 30 complete per-event checkpoints passed.
- **RND:** Three fixed-seed streams (11,100 total events) passed per-event result/error, invariant, state-digest and 12 complete-snapshot checks.
- **TRACE:** All 48 PROT/INV/REF identifiers were mapped and validated; all 20 JSON-defined invariant corruption cases executed with their expected violation sets.

These results provide host-side evidence for the normalized-event serializer, input validation, selected protocol/reference rules, deterministic replay and requirement traceability. They do not establish RTL or hardware correctness.

The next verification stage must exercise the implemented RTL interfaces and hardware data path. In particular, AXI4-Stream handshake behaviour, receiver-side format validation, staging adaptation, AXI DMA integration and physical-board operation remain outside the scope of the results recorded in this report.
