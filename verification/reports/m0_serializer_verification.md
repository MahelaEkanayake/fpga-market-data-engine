# M0 — Serializer and Input Validation Verification Report

**Project:** FPGA-Accelerated Real-Time Financial Market-Data Processing Engine  
**Document:** `m0_serializer_verification.md`  
**Version:** 0.3  
**Status:** Initial serializer/input-validation and protocol-reference regression results recorded; Git revision provenance clarified  
**Verification date:** 11 December 2026  
**Target platform:** Digilent Arty Z7-20 / Zynq-7020  
**Host environment:** Ubuntu 26.04.1 LTS  
**Python version:** 3.14.4

## Git Revision Records

| Regression suite | Git revision | Commit date | Commit subject |
|---|---|---|---|
| GV-001 to GV-007 | `3c2ccf5dea330247a2d669eb2211f188e9c89967` | 10 December 2026, 14:04:42 +05:30 | `test: add negative serializer regression suites` |
| NT-001 to NT-007 | `3c2ccf5dea330247a2d669eb2211f188e9c89967` | 10 December 2026, 14:04:42 +05:30 | `test: add negative serializer regression suites` |
| PROT-001 to PROT-008 | `281f6f0976e610e8d84b01f0e346d6b39ef7a7c8` | 11 December 2026, 11:34:39 +05:30 | `test(protocol): add PROT-001 to PROT-008 regression suite` |

**Protocol revision provenance note:** The PROT execution log records a test execution time of `2026-12-11T05:58:46Z`. The associated protocol-suite commit was created at `2026-12-11T06:04:39Z`, which is 5 minutes and 53 seconds after the recorded test execution time. The commit is therefore identified as the committed version containing the PROT suite. However, because the execution log did not capture `git rev-parse HEAD` at test time, the exact commit checked out during execution cannot be proven from the available evidence. The tests may have been run from the working tree immediately before those changes were committed.

---

## 1. Purpose

This document records the implementation and execution results of the initial Python serializer, input-validation and normalized-event protocol-reference regression tests.

It provides evidence for the verification activities associated with the normalized-event interface. The report records actual test results and distinguishes completed Python reference verification from requirements that remain outstanding for RTL, DMA and board-level verification.

## 2. Verification Environment

| Item | Configuration |
|---|---|
| Operating system | Ubuntu 26.04.1 LTS |
| Python | 3.14.4 |
| GV/NT associated repository revision | `3c2ccf5dea330247a2d669eb2211f188e9c89967` |
| PROT committed suite revision | `281f6f0976e610e8d84b01f0e346d6b39ef7a7c8` (committed 5 min 53 sec after the recorded test execution) |
| Golden-vector runner | `scripts/golden_vector_tests/run_golden_vectors.py` |
| Negative-test runner | `scripts/negative_tests/run_negative_test_vectors.py` |
| Protocol regression runner | `scripts/protocol_tests/run_all_prot_tests.py` |
| Serializer | `software/python/event_serializer.py` |
| Protocol regression execution | 11 December 2026, 05:58:46 UTC |

---

## 3. Golden-Vector Regression

### 3.1 Test Objective

The golden-vector regression verifies that the Python event serializer converts a 465-bit normalized event payload into the expected 59-byte canonical event image.

The tests check serialization correctness using predetermined input events and independently defined expected byte sequences.

### 3.2 Test Cases

| Test ID | Test objective | Result |
|---|---|---|
| GV001 | Baseline ADD event with remaining fields set to zero | PASS |
| GV002 | Mixed bit patterns across Side, Price and Quantity | PASS |
| GV003 | 64-bit Order Reference Number serialization | PASS |
| GV004 | Internal Stream Session ID and final-byte padding | PASS |
| GV005 | Multiple non-zero fields in a single event | PASS |
| GV006 | Maximum representable values across all fields | PASS |
| GV007 | Mixed bit patterns across normalized event fields | PASS |

GV006 is a serializer boundary test. Its maximum-value field combination is not intended to represent a semantically valid exchange event.

### 3.3 Execution

Command:

```bash
python3 scripts/golden_vector_tests/run_golden_vectors.py
```

### 3.4 Execution Results

| Metric | Observed result |
|---|---:|
| Logical payload width | 465 bits |
| Expected serialized length | 59 bytes |
| Total test cases | 7 |
| Passed | 7 |
| Failed | 0 |

Overall result: **PASSED**

All seven golden vectors produced the expected 59-byte serialized output.

### 3.5 Git Revision and Evidence

Associated Git revision:

`3c2ccf5dea330247a2d669eb2211f188e9c89967`

Execution log:

`verification/reports/evidence/golden_vectors.log`

SHA-256:

`a18039f39f25b0de0ed6e5cff4424a9875235c15a8e2c1e712af5f6d0a37420f`

---

## 4. Negative-Test Regression

### 4.1 Test Objective

The negative-test regression verifies that the Python event serializer rejects malformed field values instead of silently accepting or incorrectly packing them.

The tests exercise field-width limits, negative values, incorrect data types and missing required fields.

### 4.2 Test Cases

| Test ID | Test objective | Expected exception | Result |
|---|---|---|---|
| NT001 | Event type exceeds 8-bit width | ValueError | PASS |
| NT002 | Negative event type | ValueError | PASS |
| NT003 | Side exceeds 1-bit width | ValueError | PASS |
| NT004 | Order Reference Number exceeds 64-bit width | ValueError | PASS |
| NT005 | Floating-point field value | TypeError | PASS |
| NT006 | Boolean field value | TypeError | PASS |
| NT007 | Required field missing | KeyError | PASS |

### 4.3 Execution

Command:

```bash
python3 scripts/negative_tests/run_negative_test_vectors.py
```

### 4.4 Execution Results

| Metric | Observed result |
|---|---:|
| Total test cases | 7 |
| Passed | 7 |
| Failed | 0 |

Overall result: **PASSED**

All seven negative tests produced the expected exception types.

### 4.5 Git Revision and Evidence

Associated Git revision:

`3c2ccf5dea330247a2d669eb2211f188e9c89967`

Execution log:

`verification/reports/evidence/negative_tests.log`

SHA-256:

`fe08438e4ae0540b17bd05ab81eee2a25a912429c0c47538110941a376611d3c`

---

## 5. PROT-001 to PROT-008 Protocol Regression

### 5.1 Test Objective

The protocol regression exercises the normalized-event protocol test cases PROT-001 through PROT-008 using Python test scripts and reference checks.

The suite covers logical event-field validation, canonical serialization, padding and reserved-bit rules, AXI4-Stream reference mapping, staging-slot formatting, DMA batch framing, backpressure reference behaviour and stream-session validation.

These tests provide host-side/reference evidence. They do not, by themselves, establish that the corresponding RTL, AXI DMA path or physical board implementation behaves correctly.

### 5.2 Test Cases

| Test ID | Test objective | Executed checks | Result |
|---|---|---|---|
| PROT-001 | Logical field contract | 10 normalized-event examples accepted and serialized, covering ADD BUY/SELL, CANCEL, DELETE, EXECUTE, EXECUTE_WITH_PRICE printable/non-printable, REPLACE, TRADE and TRADE_REVERSAL | PASS |
| PROT-002 | Canonical 59-byte serializer | 11 canonical serialization golden vectors matched byte-for-byte; each output was 59 bytes | PASS |
| PROT-003 | Padding and reserved fields | Canonical pad bits checked; non-zero pad and reserved-flag mutations rejected by the reference oracle | PASS* |
| PROT-004 | AXI4-Stream mapping | Two-beat mapping, lane order, TKEEP and per-event TLAST matched the golden reference | PASS* |
| PROT-005 | 64-byte staging adapter | Three staging slots matched; non-zero slot-padding mutation rejected | PASS* |
| PROT-006 | DMA batch framing | Three batches and six slots checked; TLAST sequence verified per event | PASS* |
| PROT-007 | Stream backpressure | Reference handshake model accepted two beats in order under 40 TREADY cycles | PASS* |
| PROT-008 | Event/session validation | Two active-session events accepted; two stale/unexpected events rejected by the reference rule | PASS* |

\* These results apply to the Python reference/checking models and generated reference data. They are not RTL or physical-interface test results.

### 5.3 Execution

Command:

```bash
python3 scripts/protocol_tests/run_all_prot_tests.py
```

### 5.4 Execution Results

Execution timestamp: `2026-12-11T05:58:46+00:00`

| Metric | Observed result |
|---|---:|
| Test scripts | 8 |
| Passed | 8 |
| Failed | 0 |
| Blocked | 0 |
| Total | 8 |

Overall result: **PASSED**

All eight PROT test scripts completed successfully with zero failures and zero blocked tests.

### 5.5 Git Revision Provenance and Evidence

Committed protocol-suite revision:

`281f6f0976e610e8d84b01f0e346d6b39ef7a7c8`

Commit metadata:

- Commit date: `2026-12-11T11:34:39+05:30` (`2026-12-11T06:04:39Z`)
- Commit subject: `test(protocol): add PROT-001 to PROT-008 regression suite`
- Relationship to execution: commit created 5 minutes and 53 seconds after the recorded execution timestamp.

The execution log did not capture the repository `HEAD` at test time. Consequently, this commit is recorded as the committed version of the protocol suite, not as independently proven evidence of the exact `HEAD` checked out during execution.

Execution log:

`verification/reports/evidence/protocol_tests.log`

SHA-256:

`58cca350d782396c289f1f47ff19ec91ae2adf58a36ab4ef92d4d45eb1493014`

The recorded execution summary was:

```text
SUMMARY: 8 passed, 0 failed, 0 blocked, 8 total
PROTOCOL SUITE: PASSED
```

### 5.6 Verification Limitations and Outstanding Work

The following distinctions must be maintained when interpreting the PROT results:

- **PROT-001:** Confirms the supplied valid normalized-event examples were accepted and serialized by the Python test path. It does not establish that all possible semantic combinations have been exhaustively checked.
- **PROT-002:** Provides byte-for-byte Python serializer comparison against the 11 supplied expected canonical images.
- **PROT-003:** The log explicitly identifies the checks as reference-oracle mutation checks. A DUT receiver hook is still required to verify rejection in the implemented design.
- **PROT-004:** Confirms the generated reference mapping. RTL AXI4-Stream signals, byte lanes, TKEEP, TLAST and handshake timing still require simulation.
- **PROT-005:** Confirms the Python staging-slot reference checks. The actual PL adapter and its rejection/error behaviour still require implementation-level verification.
- **PROT-006:** Confirms reference batch/framing expectations. The actual AXI DMA transfer path and PL framing adapter remain to be verified.
- **PROT-007:** Confirms the Python reference handshake model under the reported 40 TREADY cycles. An RTL testbench must still prove that TVALID, TDATA, TKEEP and TLAST remain stable while TVALID is asserted and TREADY is deasserted.
- **PROT-008:** Confirms the Python reference session rule for the reported accepted/rejected examples. Hardware-side session validation remains to be verified.

Accordingly, the PROT suite is **PASSED at the Python reference-test level**. This result must not be interpreted as completion of RTL block/interface verification, subsystem verification, DMA integration or board verification.

---

## 6. Consolidated Regression Status

| Regression suite | Total | Passed | Failed | Result |
|---|---:|---:|---:|---|
| Golden-vector regression (GV) | 7 | 7 | 0 | PASS |
| Negative-test regression (NT) | 7 | 7 | 0 | PASS |
| Protocol regression (PROT) | 8 | 8 | 0 | PASS |
| **Combined** | **22** | **22** | **0** | **PASS** |

The combined total represents the three recorded Python regression runs. It does not imply that RTL or board-level verification has been completed.