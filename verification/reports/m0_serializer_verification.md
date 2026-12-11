# M0 — Serializer and Input Validation Verification Report

**Project:** FPGA-Accelerated Real-Time Financial Market-Data Processing Engine

**Document:** `m0_serializer_verification.md`

**Version:** 0.1

**Status:** Initial verification results recorded

**Verification date:** 10 December 2026

**Target platform:** Digilent Arty Z7-20 / Zynq-7020

**Host environment:** Ubuntu 26.04.1 LTS

**Python version:** 3.14.4

**Git revision under test:** `3c2ccf5`

---

## 1. Purpose

This document records the implementation and execution results of the
initial Python serializer and input-validation regression tests.

It provides evidence for the verification activities associated with
the normalized-event interface.

The report records actual test results and distinguishes completed
verification from requirements that remain outstanding.

## 2. Verification Environment

| Item | Configuration |
|---|---|
| Operating system | Ubuntu 26.04.1 LTS |
| Python | 3.14.4 |
| Repository revision | 3c2ccf5 |
| Golden-vector runner | `scripts/golden_vector_tests/run_golden_vectors.py` |
| Negative-test runner | `scripts/negative_tests/run_negative_test_vectors.py` |
| Serializer | `software/python/event_serializer.py` |

---

## 3. Golden-Vector Regression

### 3.1 Test Objective

The golden-vector regression verifies that the Python event serializer
converts a 465-bit normalized event payload into the expected
59-byte canonical event image.

The tests check serialization correctness using predetermined
input events and independently defined expected byte sequences.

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

GV006 is a serializer boundary test. Its maximum-value field
combination is not intended to represent a semantically valid
exchange event.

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

All seven golden vectors produced the expected 59-byte serialized
output.

### 3.5 Evidence

Execution log:

`verification/reports/evidence/golden_vectors.log`

SHA-256:

`a18039f39f25b0de0ed6e5cff4424a9875235c15a8e2c1e712af5f6d0a37420f`

---

## 4. Negative-Test Regression

### 4.1 Test Objective

The negative-test regression verifies that the Python event serializer
rejects malformed field values instead of silently accepting or
incorrectly packing them.

The tests exercise field-width limits, negative values, incorrect
data types and missing required fields.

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

### 4.5 Evidence

Execution log:

`verification/reports/evidence/negative_tests.log`

SHA-256:

`fe08438e4ae0540b17bd05ab81eee2a25a912429c0c47538110941a376611d3c`