# M0.2 Deterministic Vector Generation Verification Report

**Project:** FPGA-Accelerated Real-Time Financial Market-Data Processing Engine<br>
**Date:** 14 December 2026<br>
**Status:** M0.2 accepted at the host-side tooling level on 14 December 2026. The six-suite regression passed from a clean working tree at source commit `e6c4633d4b94227c7a7fd835ccb5b292a1baa357`; the refreshed evidence was committed separately in `8416238a8bcd9d449156c6170bce2c865da95f2e`. The saved regression log is the authoritative run record.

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

The generator uses named SHA-256 counter inputs rather than Python's `random` module. The dataset records its generator source hash and reproducibility parameters. Its independent expected-byte packer does not import the production serializer.

The 60 records are valid against the normalized-event profile. They are not necessarily stateful-valid book transitions: whether an EXECUTE, CANCEL, DELETE or REPLACE references an active order is checked by M0.3 semantic-vector replay.

## 2. M0.2 checks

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

## 3. Current host-side regression evidence

The current source export has passed the active host-side suites:

| Suite | Result | Evidence unit |
|---|---|---|
| GV | PASS | 7 golden vectors |
| GEN | PASS | 60 generated event-profile records and field/profile checks |
| NT | PASS | 7 negative cases |
| PROT | PASS | 13 scripts |
| REF | PASS | 77 directed Python tests |
| SEM | PASS | 4 semantic vectors, 30 event checkpoints |

A source-export run is useful for package verification but cannot establish the Git revision of a separate local checkout. This procedure was completed for the accepted M0.2 baseline: the source commit is recorded as `Git HEAD`, the pre-run working tree is recorded as clean, all six suites passed, and the generated evidence was committed separately. If the generator, schema, corpus, serializer or governing contract changes, repeat the same source-commit → clean regression → separate evidence-commit sequence.

## 4. Reproduction commands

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

## 5. Verification boundary

These results are Python/schema/reference evidence. They do not establish RTL simulation, AXI hardware operation, DMA integration, synthesis, timing closure or Arty Z7-20 board execution.
