# M0.3.3 — Versioned Semantic Order-Book Vectors

**Status:** Implemented at the Python reference-model layer. The first versioned vector set contains four scenarios, 30 ordered events and a complete expected book snapshot after every event. The `SEM` suite is registered in the unified regression. The source package includes host-side execution evidence; a clean commit-bound run is regenerated from the project Git checkout after the implementation commit.

## 1. Purpose

M0.2 generated standalone normalized-event-profile records. M0.3.3 adds stateful sequences in which later events depend on the book created by earlier events. Each vector records the input event, expected result classification and complete expected logical book state after that event.

The expected snapshots are stored in the version-controlled JSON file. The runner reads and compares those fixed values; it does not regenerate expected snapshots during test execution.

## 2. Versioned format

- Vector set: `M03-SEMANTIC-ORDER-BOOK-V1`
- Version: `1.0.0`
- Contract input schema: `normalized_event_v1.schema.json`
- Vector document schema: `semantic_order_book_v1.schema.json`
- Checkpoint policy: `after_each_event`
- Corpus: `verification/vectors/reference_model_vectors/semantic_order_book_v1.json`

Each vector defines a unique ID, description, book capacities/session configuration and ordered event steps. Every step contains a normalized event, expected `EventResult` status/error and complete `OrderBook.get_snapshot()` output.

The event uses the public normalized-event schema field names. The runner maps `order_reference_number`, `new_order_reference_number` and `internal_stream_session_id` to the Python reference-engine API fields `order_id`, `new_order_id` and `session_id` respectively.

## 3. Scenario catalogue

| Vector ID | Events | Coverage |
|---|---:|---|
| `SEM-001-TWO-SIDED-LIFECYCLE` | 8 | BUY/SELL creation, same-level FIFO, partial cancel, full execution, REPLACE, DELETE and EXECUTE_WITH_PRICE |
| `SEM-002-PRICE-SORTING-AND-PROMOTION` | 9 | Out-of-order price-level insertion, best-bid/best-ask selection and promotion after deleting the best level |
| `SEM-003-REPLACE-LOSES-FIFO-PRIORITY` | 7 | Same-price REPLACE removes the old priority position and appends the replacement at the FIFO tail |
| `SEM-004-REJECTION-ATOMICITY` | 6 | Unknown order, over-remaining quantity and duplicate ID rejection; complete snapshot remains unchanged; a later valid event applies |

Total: 4 vectors, 30 events, 30 expected complete-state checkpoints, 26 applied events and 4 rejected events.

## 4. Runner checks

`verification/python/semantic_vectors/run_semantic_vectors.py` performs the following checks:

1. Validate the vector document against the semantic-vector Draft 2020-12 schema.
2. Validate every event against the normalized-event Draft 2020-12 schema.
3. Require unique vector IDs, contiguous step indices, unique step names and strictly increasing feed sequence numbers within each vector; sequence gaps are permitted.
4. Replay each event through `OrderBook` using the vector's book configuration.
5. Compare status, error code, event type and feed sequence against the stored expected result.
6. Compare the entire logical book snapshot after every event.
7. Require every rejected event to preserve the pre-event snapshot.
8. Check the consistency of each expected snapshot's order membership, FIFO queues, level aggregates/counts, sorted prices, active counts, best prices and spread.
9. Run the reference-model invariant checker after each event while the book remains valid.
10. Require the exact version-1 vector inventory (four named scenarios and 30 events), supported-operation distribution, APPLIED/REJECTED totals and expected rejection-error distribution so deleting a scenario or rejection case cannot silently reduce coverage.
11. Fingerprint the vector document, both schemas, reference-engine package/events/model/invariants modules and the semantic runner itself in the native evidence log.

## 5. Execution

From the repository root, with `requirements-dev.txt` installed:

```bash
python3 verification/python/semantic_vectors/run_semantic_vectors.py
python3 verification/python/reference_model_tests/run_reference_model_tests.py
python3 verification/python/run_m0_regression.py --timeout 180
```

The unified runner registers this suite as `SEM` and writes its native execution record to `verification/reports/evidence/semantic_vectors.log`.

## 6. Current boundary

The semantic vector set is deterministic and directed. It does not replace the 78 REF unit tests. The runner requires four named scenarios with 30 events, exact operation/result/rejection coverage, and includes its own implementation plus the invariant checker in the evidence source fingerprint. M0.3.4 deterministic randomized replay is implemented separately in the RND suite. M0.3.5 machine-readable PROT/INV/REF traceability and M0.3.6 acceptance are complete at the Python verification layer; see `m0_3_acceptance_review.md`. These tests execute the Python model only; RTL, AXI DMA and board-level comparison remain later verification activities.
