# M0.2 Deterministic Vector Generation Verification Report

**Project:** FPGA-Accelerated Real-Time Financial Market-Data Processing Engine<br>
**Date:** 14 December 2026<br>
**Status:** PASSED — ACCEPTED. The M0.2 implementation, clean commit-bound six-suite regression and separate evidence commit are complete. The authoritative run provenance is recorded in `evidence/m0_regression.log`.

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

## 3. M0.2 acceptance evidence and current suite context

The M0.2 acceptance run was performed when six suites were registered. That historical six-suite run remains the M0.2 acceptance evidence; it must not be described as the current regression inventory. The current repository has eight active host-side suites (GV, GEN, NT, PROT, REF, SEM, RND and TRACE). The current eight-suite results and provenance are maintained in `evidence/m0_regression.log` and the M0 dashboard. The following table records the M0.2-relevant suites and their evidence units:

| Suite | Result | Evidence unit |
|---|---|---|
| GV | PASS | 7 golden vectors |
| GEN | PASS | 60 generated event-profile records and field/profile checks |
| NT | PASS | 7 negative cases |
| PROT | PASS | 13 scripts |
| REF | PASS | 78 directed Python tests |
| SEM | PASS | 4 semantic vectors, 30 event checkpoints |

M0.2 acceptance is complete. Its historical acceptance run recorded the source commit as `Git HEAD`, a clean pre-run working tree and all six suites registered at that milestone as passed. The repository's current active regression inventory has since grown to eight suites; consult `evidence/m0_regression.log` for the latest eight-suite run. The M0.2 acceptance claim is not redefined by later suite additions. These results establish the documented host-side scope only; they do not establish RTL, DMA or board-level behaviour.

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
