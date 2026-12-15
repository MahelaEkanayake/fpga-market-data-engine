# M0.3.4 — Deterministic Randomized Order-Book Replay

**Status:** Implemented at the Python verification layer; registered as the `RND` suite. M0.3.5 now provides machine-readable PROT/INV/REF traceability through the TRACE suite. M0.3 is accepted at the Python verification layer; see `m0_3_acceptance_review.md` for the final review record and commit-bound evidence.

## 1. Purpose and boundary

M0.3.4 broadens the independent Python order-book reference model beyond fixed directed cases. It generates state-aware event streams from fixed seeds, freezes the event inputs and expected outcomes in a versioned JSON corpus, and replays those inputs without regenerating expected results during ordinary regression.

The work covers only the six displayed-book operations:

- `ADD`
- `EXECUTE`
- `EXECUTE_WITH_PRICE`
- `CANCEL`
- `DELETE`
- `REPLACE`

`TRADE` (`0x07`), `TRADE_REVERSAL` (`0x08`) and other unsupported normalized event codes remain outside the book-engine scope and are not generated as supported operations.

The RND suite is a host-side Python reference-model check. It does not verify RTL, concurrent event processing, AXI transactions, DDR/BRAM timing, DMA or physical-board behaviour.

## 2. Deterministic random stream

The corpus uses the explicitly versioned algorithm `sha256-domain-counter-v1` (algorithm version `1.0.0`). For an unsigned 64-bit seed `S` and unsigned 64-bit block counter `C`, the 32-byte block is:

```text
SHA256(
    b"fpga-market-data-engine/random-stream/sha256-domain-counter-v1\0"
    || S encoded as 8-byte big-endian
    || C encoded as 8-byte big-endian
)
```

Bytes are consumed in block order, left to right. `randbelow(n)` uses 64-bit rejection sampling rather than modulo reduction of an unrestricted word, avoiding modulo bias. Invalid seeds and bounds are rejected. Four fixed known-answer checks protect the domain/seed/counter derivation.

Changing the domain, byte order, counter width, block consumption, or bounded-integer algorithm requires a new algorithm version and a reviewed corpus migration. Do not silently change the behaviour behind the existing algorithm ID.

## 3. Frozen corpus

The checked-in corpus is:

`verification/vectors/reference_model_vectors/randomized_order_book_v1.json`

It contains three fixed seed/length pairs:

| Vector | Seed | Events | Complete checkpoints |
|---|---:|---:|---:|
| `RND-00100-SEED-20261214` | 20261214 | 100 | 4 |
| `RND-01000-SEED-20261215` | 20261215 | 1,000 | 4 |
| `RND-10000-SEED-20261216` | 20261216 | 10,000 | 4 |
| **Total** | | **11,100** | **12** |

Every event entry stores its one-based index, all normalized-event fields, expected `APPLIED`/`REJECTED` status, expected error classification, and SHA-256 digest of the complete logical book snapshot after that event. A full snapshot is stored at each quarter-stream checkpoint. Feed sequence numbers are strictly increasing within each stream. Session ID and timestamp values remain within the normalized-event contract.

The generator is state-aware. It selects active orders for quantity reductions, deletion and replacement; it uses unique new identifiers; it bounds the active set to 32 orders; and it injects semantically invalid but schema-valid events to exercise rejection atomicity. It checks model invariants after every generated event and refuses to freeze a corpus if the book becomes invalid or a capacity fault occurs.

The currently frozen corpus contains 10,134 applied events and 966 semantic rejections. This distribution is an evidence property of this exact algorithm/corpus revision, not a promised general distribution for future versions.

## 4. Generator and replay separation

The generator is:

`verification/python/randomized_replay/generate_randomized_replay.py`

It has two explicit modes:

```bash
# Read-only deterministic regeneration check; does not modify the corpus.
python3 verification/python/randomized_replay/generate_randomized_replay.py --check

# Intentional corpus creation/update only after reviewing algorithm/model changes.
python3 verification/python/randomized_replay/generate_randomized_replay.py --write
```

Ordinary regression does not write or refresh the corpus. The RND runner independently checks that deterministic regeneration is byte-identical, then replays the committed event inputs and compares every expected result, error code, per-event digest, invariant result and full checkpoint. A rejected event must preserve the complete pre-event snapshot.

The replay runner is:

`verification/python/randomized_replay/run_randomized_replay.py`

Its standalone evidence is written to `verification/reports/evidence/randomized_replay.log`. The unified registry also records the RND suite in `verification/reports/evidence/m0_regression.log`.

## 5. Schema

`verification/schemas/randomized_order_book_v1.schema.json` defines the corpus envelope, fixed algorithm identifiers, vector inventory fields, per-event expected-result records and full checkpoints. Each event is additionally validated against `normalized_event_v1.schema.json`, so the six-operation event profile remains governed by the existing normalized-event contract.

## 6. Verification commands

From the repository root, with `requirements-dev.txt` installed:

```bash
# Check generator determinism without changing files.
python3 verification/python/randomized_replay/generate_randomized_replay.py --check

# Run randomized replay alone.
python3 verification/python/randomized_replay/run_randomized_replay.py

# Run every active host-side suite, including RND.
python3 verification/python/run_m0_regression.py --timeout 180
```

A normal source/evidence release follows the repository's evidence policy: commit verification-relevant source and corpus changes first; run the complete regression from a clean working tree; verify that the combined log records that source commit as Git HEAD; then commit refreshed evidence separately.

## 7. Acceptance evidence and limits

RND acceptance evidence must include the four random-stream known-answer checks, byte-identical corpus regeneration, all three fixed seed/length pairs, all six operations, 11,100 replayed events, 12 full snapshots, event-level invariant checks, expected status/error comparisons, rejection atomicity and per-event state digests.

A passing RND run provides randomized software-reference evidence. It does not demonstrate equivalence to an FPGA RTL implementation until the same event streams are replayed through the RTL and compared at the agreed event publication/retirement boundary.
