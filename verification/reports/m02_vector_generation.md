# M0.2 Deterministic Vector Generation Verification Report

**Project:** FPGA-Accelerated Real-Time Financial Market-Data Processing Engine  
**Date:** 14 December 2026  
**Status:** Generator, host-side checks and clean commit-bound five-suite evidence recorded; final M0.2 acceptance review remains open.

## 1. Versioned corpus

| Property | Value |
|---|---|
| Vector set | `M02-NORMALIZED-EVENT-V1` |
| Vector version | `1.0.0` |
| Generator | `m02_normalized_event_vector_generator` `1.0.0` |
| Algorithm | `sha256-counter-v1` |
| Fixed seed | `20261214` |
| Events | 60 |
| Distribution | 10 each: ADD, EXECUTE, EXECUTE_WITH_PRICE, CANCEL, DELETE, REPLACE |
| Normalized schema | `normalized_event_v1.schema.json` |
| Logical event width | 465 bits |
| Canonical representation | 59 bytes, MSB-first, seven low-order zero padding bits |
| Generator source SHA-256 | `d90aaa11706032146a585d5d8f883197156282a5f5371ab71abda84b09d486e0` |
| Generated corpus SHA-256 | `5c2bf2291ab4c145c353451cabca32fd9714b622e56771b6c0bce01e820070df` |

The generator uses named SHA-256 counter inputs rather than Python's `random` module. The dataset records the generator source hash and all reproducibility parameters. The independent expected-byte packer is implemented in the generator and does not import the production serializer.

## 2. Checks performed

| Check | Result |
|---|---:|
| Byte-for-byte regeneration | PASS; repeated writes produced identical SHA-256 |
| JSON Schema Draft 2020-12 validation | 60/60 accepted |
| Independent protocol oracle | 60/60 accepted |
| Production semantic serializer vs stored canonical bytes | 60/60 match |
| Distribution across six supported operations | 10/10 each |
| Field maximum value and bit offset | 12/12 |
| Negative/overflow/Boolean/float rejection | 48/48 |
| Missing-field rejection | 12/12 |
| Reserved-zero fields | 3/3 rejected when individually non-zero |
| Exchange timestamp above 48-bit domain | 1/1 rejected |
| Seven-bit canonical padding | PASS; non-zero padding mutation rejected |

The existing GV suite retains seven hand-authored expected-byte vectors. The existing NT suite retains its seven malformed-input tests. PROT-004 through PROT-008 continue to check Python reference representations for AXI lane mapping, staging slots, batch framing, backpressure and stream sessions.

## 3. Five-suite regression

The complete registry-driven regression passed:

| Suite | Result | Verification layer |
|---|---|---|
| GV | PASS | Hand-authored canonical serialization vectors |
| GEN | PASS | Deterministic generated events and ABI/profile boundary checks |
| NT | PASS | Serializer malformed-input rejection |
| PROT | PASS, 13/13 scripts | Python protocol/reference checks |
| REF | PASS, 57 directed tests | Independent Python order-book model |

- Combined log: `verification/reports/evidence/m0_regression.log`
- Combined log SHA-256: `eb95572cc9c3b6ebe0e424114e1736b6673d473994557e96342ffdd43f8e0e87`
- Source/design/vector manifest SHA-256: `d3859f5ffe703d7a9e4f41f608326f64ddb1cac6f2b50e541f67f69e0aa52959`
- Git HEAD before run: `f525504b36b9bea53da071a2b7281d8737fe555e` (clean working tree)

This execution was performed in the local Git repository on a clean working tree (`f525504b36b9bea53da071a2b7281d8737fe555e`), recording full commit-bound Git provenance alongside the generator source hash, vector corpus hash and per-suite evidence digests. Final human review of this evidence remains required before M0.2 is marked accepted.

## 4. Reproduction commands

From the repository root, with `requirements-dev.txt` installed:

```bash
python3 verification/python/vector_generation/generate_m02_vectors.py --check
python3 verification/python/vector_generation/run_m02_vector_checks.py
python3 verification/python/run_m0_regression.py --timeout 120
```

To intentionally regenerate the checked-in artifact after reviewing the generator change:

```bash
python3 verification/python/vector_generation/generate_m02_vectors.py --write
python3 verification/python/vector_generation/generate_m02_vectors.py --check
```

## 5. Verification boundary

These results are Python/schema/reference evidence. The GEN vectors are standalone semantically valid events, not order-book state-transition sequences. M0.3 still owns semantic book-state vectors, directed/randomized sequences and complete `REF-001`–`REF-015` traceability. No RTL simulation, AXI hardware, DMA integration, synthesis, timing closure or Arty Z7-20 board execution is claimed.
