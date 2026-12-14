# M0.2 Deterministic Vector Generation

## Tools

- `generate_m02_vectors.py` builds the versioned normalized-event corpus.
- `run_m02_vector_checks.py` validates corpus reproducibility, schema conformance, independent/production serializer agreement and ABI/profile boundaries.

## Regenerate and verify

From the repository root:

```bash
# Read-only verification of the checked-in corpus
python3 verification/python/vector_generation/generate_m02_vectors.py --check
python3 verification/python/vector_generation/run_m02_vector_checks.py
```

`--write` is the only mode that changes the checked-in artifact. `--check` is read-only and compares canonical JSON bytes against a freshly generated in-memory corpus.

## Versioned corpus

The checked-in artifact is `verification/vectors/generated_vectors/normalized_event_v1/m02_generated_events_v1.json`. It contains 60 standalone normalized-event-profile-valid objects: ten each for ADD, EXECUTE, EXECUTE_WITH_PRICE, CANCEL, DELETE and REPLACE. These satisfy the stateless field/profile contract; they are not stateful order-book transition sequences. For example, whether an EXECUTE references an active order and whether its quantity is within the remaining quantity are M0.3 reference-model checks. The fixed default seed is `20261214`; event values are derived with SHA-256 counter inputs (`sha256-counter-v1`), not Python's `random` helpers. The artifact records the generator version, source SHA-256, seed, schema identifier, ABI dimensions, field order, reserved-zero fields and operation counts. Each vector includes an independently constructed canonical 59-byte expected image.

## Verification boundary

The GEN suite compares stored bytes against both the independent protocol reference serializer and the production semantic serializer. It also validates JSON Schema, all twelve field maximum offsets, negative/overflow/Boolean/float and missing-field rejection for each ABI field, reserved-zero fields, the 48-bit source timestamp limit, and the seven low-order padding bits. Existing PROT-004..PROT-008 cover Python reference representations for AXI lanes, staging slots, batches, backpressure and session handling. None of these tests establishes RTL, AXI hardware or DMA behaviour.

To intentionally update the checked-in corpus after reviewing a generator change, run `--write` first, inspect the JSON diff, then run `--check` and the full regression. Do not use `--write` as part of routine verification.
