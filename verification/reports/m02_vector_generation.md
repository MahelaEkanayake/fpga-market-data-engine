# M0.2 Deterministic Vector Generation Verification Report

**Project:** FPGA-Accelerated Real-Time Financial Market-Data Processing Engine
**Date:** 14 December 2026
**Status:** Generator and host-side checks pass. A clean commit-bound five-suite run is recorded in the archive, but M0.2 acceptance remains open pending reconciliation with the separately supplied local `main` execution transcript and a new run from the exact current branch revision.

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

The generator uses named SHA-256 counter inputs rather than Python's `random` module. The dataset records the generator source hash and all reproducibility parameters. The independent expected-byte packer is implemented in the generator and does not import the production serializer.

## 2. Checks performed

| Check | Result |
|---|---:|
| Byte-for-byte regeneration | PASS; repeated writes produced identical SHA-256 |
| Unique test IDs | 60/60 |
| Source feed sequence | Strictly increasing; 54 non-contiguous gaps confirmed |
| Generator API argument/type guards | 6/6 invalid-argument cases rejected |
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

## 3. Archived five-suite regression (pre-audit correction)

The uploaded archive's earlier registry-driven regression passed, but this is historical evidence for the pre-correction generator/corpus. Its provenance is retained below so the mismatch found during this audit remains visible:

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

The archived execution log records a clean working tree at `f525504b36b9bea53da071a2b7281d8737fe555e`. However, the separately supplied local terminal transcript records a different tested HEAD (`d5fa84f`), source-manifest hash (`f4d12b970c8c89102afd09ab05f05295bcfb9bd7a3ecdb22f17475bbcb8ae50c`) and combined-log SHA-256 (`72014a184ecbd48e7edba5165eca3f3332f509509761a5746edb207266783200`). The archive's run records source-manifest SHA-256 `d3859f5ffe703d7a9e4f41f608326f64ddb1cac6f2b50e541f67f69e0aa52959` and combined-log SHA-256 `eb95572cc9c3b6ebe0e424114e1736b6673d473994557e96342ffdd43f8e0e87`. The uploaded ZIP has no `.git` directory, so the two histories cannot be independently reconciled here. The source-manifest and combined-log hashes in this report were checked against the archive contents. Re-run the regression from the exact current clean `main` checkout and update the evidence before marking M0.2 accepted.

## 4. Post-correction package-extraction regression

After the audit corrections and generator/corpus update, the complete registry-driven regression was rerun in an isolated extraction of the source package:

| Suite | Result |
|---|---|
| GV | PASS |
| GEN | PASS |
| NT | PASS |
| PROT | PASS, 13/13 scripts |
| REF | PASS, 57 directed tests |

- Run timestamp (UTC): `2026-12-14T09:38:23+00:00`
- Python: `3.13.5`
- Source/design/vector manifest SHA-256: `5c9d30f4f7339595ddc920729d74864f15b178642a9b7edeae21e151b29b91c9`
- Combined log SHA-256: `43740002d25def9cafae29bcb923bdf2759bdaa505ab53add827213b69676efe`
- Generated-vector evidence SHA-256: `473a7040eba231fa554bd3817ac0ab930e9c2b7b0e7d02269ddee42dc37566b1`
- Git provenance: unavailable because the uploaded ZIP does not contain `.git`.

This is an independent package-extraction PASS, not the clean commit-bound acceptance run. The user must rerun the command from the actual clean Git checkout after applying the corrected package.

## 5. Reproduction commands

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

## 6. Verification boundary

These results are Python/schema/reference evidence. The GEN corpus contains standalone normalized-event-profile-valid records, not stateful order-book transitions. The event fields and stateless operation profile are valid; state-dependent preconditions (such as whether an EXECUTE references an active order and whether its quantity is within the remaining quantity) are owned by M0.3. M0.3 still owns semantic book-state vectors, directed/randomized sequences and complete `REF-001`–`REF-015` traceability. No RTL simulation, AXI hardware, DMA integration, synthesis, timing closure or Arty Z7-20 board execution is claimed.

## 7. Repository audit note

The 14 December 2026 repository audit found that the uploaded source ZIP's stored run record and the separately supplied local terminal transcript described different executions. The archive log records Git HEAD `f525504b36b9bea53da071a2b7281d8737fe555e`, source-manifest SHA-256 `d3859f5ffe703d7a9e4f41f608326f64ddb1cac6f2b50e541f67f69e0aa52959`, and combined-log SHA-256 `eb95572cc9c3b6ebe0e424114e1736b6673d473994557e96342ffdd43f8e0e87`. The separately supplied terminal transcript records HEAD `d5fa84f`, source-manifest SHA-256 `f4d12b970c8c89102afd09ab05f05295bcfb9bd7a3ecdb22f17475bbcb8ae50c`, and combined-log SHA-256 `72014a184ecbd48e7edba5165eca3f3332f509509761a5746edb207266783200`. The exported ZIP has no `.git`, so this report does not infer that the two revisions are identical. M0.2 acceptance remains open until the regression is rerun from the exact current clean `main` checkout and the resulting provenance is committed.
