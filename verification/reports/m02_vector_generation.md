# M0.2 Deterministic Vector Generation Verification Report

**Project:** FPGA-Accelerated Real-Time Financial Market-Data Processing Engine
**Date:** 14 December 2026
**Status:** Generator and source-export verification pass after the corpus was regenerated from the current generator source. Final M0.2 acceptance still requires a clean commit-bound run from the user's actual Git checkout.

## 1. Versioned corpus

| Property | Value |
|---|---|
| Vector set | `M02-NORMALIZED-EVENT-V1` |
| Vector version | `1.0.0` |
| Generator | `m02_normalized_event_vector_generator` `1.0.0` |
| Algorithm | `sha256-counter-v1` |
| Fixed seed | `20261214` |
| Event-profile records | 60 |
| Distribution | 10 each: ADD, EXECUTE, EXECUTE_WITH_PRICE, CANCEL, DELETE, REPLACE |
| Normalized schema | `normalized_event_v1.schema.json` |
| Logical event width | 465 bits |
| Canonical representation | 59 bytes, MSB-first, seven low-order zero padding bits |
| Generator source SHA-256 | `b3d69fd1e55ab7612c1bbb035a7594ba6adf34b160bf01c6e6d5b6dae9f0012b` |
| Generated corpus SHA-256 | `9e92c5767ac3af9750575f18749bea872856e60cba6990aeb99e9ddef6d9e3c1` |

The generator uses named SHA-256 counter inputs rather than Python's `random` module. The dataset records the generator source hash and reproducibility parameters. Its independent expected-byte packer does not import the production serializer.

The 60 records are valid against the normalized-event profile. They are not necessarily stateful-valid book transitions: whether an EXECUTE/CANCEL/DELETE/REPLACE references an active order is checked by M0.3.

## 2. Audit finding and correction

The uploaded source snapshot initially failed `generate_m02_vectors.py --check`. The generated JSON contained a generator-source SHA-256 from an earlier version of `generate_m02_vectors.py`; current deterministic generation therefore differed from the checked-in artifact.

The corpus was regenerated with the current generator, then `--check` and the GEN runner were repeated. The current source digest and corpus digest shown in Section 1 now agree with the checked-in artifact.

## 3. M0.2 checks

| Check | Result |
|---|---:|
| Byte-for-byte regeneration | PASS |
| Unique test IDs | 60/60 |
| Source feed sequence | Strictly increasing; 54 non-contiguous gaps confirmed |
| Generator API argument/type guards | 6/6 invalid-argument cases rejected |
| JSON Schema Draft 2020-12 validation | 60/60 accepted |
| Independent protocol oracle | 60/60 accepted |
| Production semantic serializer vs stored canonical bytes | 60/60 match |
| Distribution across six operations | 10/10 each |
| Field maximum value and bit offset | 12/12 |
| Negative/overflow/Boolean/float rejection | 48/48 |
| Missing-field rejection | 12/12 |
| Reserved-zero fields | 3/3 rejected when individually non-zero |
| Exchange timestamp above 48-bit domain | 1/1 rejected |
| Seven-bit canonical padding | PASS; non-zero padding mutation rejected |

## 4. Corrected source-export regression

After the corpus repair and directed REF test additions, the registry-driven regression passed in the extracted source export:

| Suite | Result | Evidence unit |
|---|---|---|
| GV | PASS | 7 golden vectors |
| GEN | PASS | 60 generated event-profile records and field/profile checks |
| NT | PASS | 7 negative cases |
| PROT | PASS | 13 scripts |
| REF | PASS | 68 directed Python tests |

Unified regression details:

- Run timestamp (UTC): `2026-12-14T10:11:10+00:00`
- Python: `3.13.5`
- Source/design/vector manifest SHA-256: `852eb2e9dec6f8fde355c0a2e8cbea600872fe046c66b232be435cbd41478da4`
- Combined log SHA-256: `c5392c604152215deb1c6d39e35e236e4065283ec1573d9a51015deddcd0dd19`
- Generated-vector evidence SHA-256: `473a7040eba231fa554bd3817ac0ab930e9c2b7b0e7d02269ddee42dc37566b1`
- Git HEAD: unavailable because the uploaded source ZIP contains no `.git` directory.

The previous archived evidence record and the separately supplied terminal transcript had different Git HEAD/source/log provenance. This source-export run confirms the current files execute consistently, but cannot reconcile those Git revisions. Re-run from the exact clean local `main` checkout and commit the resulting evidence before marking M0.2 accepted.

## 5. Reproduction commands

From the repository root, with `requirements-dev.txt` installed:

```bash
python3 verification/python/vector_generation/generate_m02_vectors.py --check
python3 verification/python/vector_generation/run_m02_vector_checks.py
python3 verification/python/run_m0_regression.py --timeout 180
```

Only after an intentional generator-source change should the checked-in artifact be replaced:

```bash
python3 verification/python/vector_generation/generate_m02_vectors.py --write
python3 verification/python/vector_generation/generate_m02_vectors.py --check
```

## 6. Verification boundary

These results are Python/schema/reference evidence. No RTL simulation, AXI hardware, DMA integration, synthesis, timing closure or Arty Z7-20 board execution is claimed.
