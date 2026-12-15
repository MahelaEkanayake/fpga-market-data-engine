# M0.3 — Reference Model Requirements and Traceability

**Authority:** `verification_plan.md` defines milestone acceptance. This document explains the reference-model requirements; the machine-readable source of per-ID implementation/test/vector/case-catalogue/evidence links is [`verification_id_master_index.md`](verification_id_master_index.md), backed by `verification/traceability/reference_requirements_v1.json`. TRACE checks that catalogue automatically.

## 1. Reference-model architecture

The Python reference engine intentionally uses software-native data structures rather than reproducing RTL hash chains, DDR record pools, BRAM bucket tables or forwarding buffers.

| Structure | Representation | Purpose |
|---|---|---|
| Active orders | Dictionary keyed by order ID | Stores immutable side, display price and remaining quantity |
| Price levels | Dictionary keyed by `(side, price)` | Keeps BUY and SELL levels distinct |
| FIFO priority | Ordered list of order IDs per level | Preserves arrival priority and permits explicit removal |
| Aggregates | Derived from member orders | Avoids duplicated mutable aggregate state |
| Snapshot | Deterministic JSON-serializable object | Supports exact expected-state checkpoints |

`OrderBook.apply_event()` validates event fields and semantic dependencies before applying a book update. Semantic rejection preserves the complete logical snapshot. True configured-capacity exhaustion is represented as `CAPACITY_FAULT` and invalidates the logical book; this is distinct from temporary hardware backpressure.

The model covers `ADD`, `EXECUTE`, `EXECUTE_WITH_PRICE`, `CANCEL`, `DELETE` and `REPLACE`. `EXECUTE_WITH_PRICE` reduces the resting order at its stored display price. `REPLACE` removes the old identity and appends the replacement at the destination FIFO tail, including when the price is unchanged. Trade statistics, Match Number ledgers, trade reversals and trade-contribution reporting are outside the book-only model.

## 2. Requirement-to-evidence matrix

The table below is a concise human review aid. For exact test method names, vector selectors, suite IDs, status fields and file-level references, use the machine-readable REF catalogue linked above. The TRACE runner validates every referenced path and unittest method.

| Requirement | Evidence | Status | Remaining work |
|---|---|---|---|
| REF-001 — Empty model | `reference_model_tests/test_book_state.py` | Covered | None at the current minimum |
| REF-002 — Basic order/level state | Book-state and ADD tests | Covered | Retain complete snapshots in future vectors |
| REF-003 — FIFO priority | Directed FIFO tests; `SEM-003-REPLACE-LOSES-FIFO-PRIORITY` | Covered at directed and semantic-vector level | None at the current specified scope; retain RND regression for reproducible interaction coverage |
| REF-004 — Sorted levels/best prices | Directed sorting tests; `SEM-002-PRICE-SORTING-AND-PROMOTION` | Covered at directed and semantic-vector level | None at the current specified scope; retain RND regression for reproducible interaction coverage |
| REF-005 — ADD semantics | ADD tests; SEM-001 and SEM-002 | Covered for current directed cases | None at the current specified scope; retain RND regression for reproducible interaction coverage |
| REF-006 — CANCEL semantics | CANCEL tests; SEM-001 and SEM-004 | Covered for current directed cases | Add more stateful combinations if requirements change |
| REF-007 — DELETE semantics | DELETE tests; SEM-001 and SEM-002 | Covered for current directed cases | None at the current specified scope; retain RND regression for reproducible interaction coverage |
| REF-008 — EXECUTE semantics | EXECUTE tests; SEM-001 and SEM-003 | Covered for current directed cases | None at the current specified scope; retain RND regression for reproducible interaction coverage |
| REF-009 — EXECUTE_WITH_PRICE | EXECUTE_WITH_PRICE tests; SEM-001 | Covered for current directed cases | None at the current specified scope; retain RND regression for reproducible interaction coverage |
| REF-010 — REPLACE semantics | REPLACE tests; SEM-001, SEM-003 and SEM-004 | Covered for current directed cases | None at the current specified scope; retain RND regression for reproducible interaction coverage |
| REF-011 — Unsupported event codes | Directed test rejects all 250 unsupported unsigned 8-bit codes without mutation | Covered at model boundary | Keep protocol-layer evidence separate |
| REF-012 — Rejection atomicity | Directed tests; SEM-004 compares complete snapshots after each rejection | Covered for current semantic cases | Expand invalid-event combinations as needed |
| REF-013 — Invariant checks | `reference_model_tests/test_invariants.py`; `software/reference_engine/invariants.py`; snapshot consistency checks in SEM runner; JSON case catalogue `verification/traceability/invariant_cases_v1.json` | Covered by REF, SEM and TRACE | Directed tests and 20 executable JSON-defined corruption scenarios cover INV-001 through INV-020, including malformed keys/records/queues, Boolean and range validation, cross-queue duplicates, best-price derivation and non-mutation; TRACE evidence is recorded separately |
| REF-014 — Mixed directed sequence | SEM-001 through SEM-004; full snapshot after every event in each directed semantic vector | Covered by versioned semantic vectors | Preserve checkpoint comparisons when extending the corpus |
| REF-015 — Deterministic randomized sequence | `RND` suite; `randomized_order_book_v1.json`; `random_stream.py`; `generate_randomized_replay.py`; `run_randomized_replay.py`; JSON requirement mapping in `verification/traceability/reference_requirements_v1.json` | Passed — Python evidence | Three fixed seed/length streams (100/1,000/10,000); four known-answer checks; byte-identical corpus regeneration; per-event results/errors/invariants/state digests; 12 full checkpoints; included in the clean commit-bound M0.3 acceptance regression |

## 3. Versioned semantic-vector set

The first semantic vector set is `M03-SEMANTIC-ORDER-BOOK-V1`, version `1.0.0`. It contains four scenarios and 30 ordered events. Every event has an expected result and a complete expected book snapshot. The `SEM` suite validates the vector document against its schema and each event against `normalized_event_v1.schema.json`, replays the sequence through `OrderBook`, and compares status, error classification and full snapshot after every event.

The four scenarios cover a two-sided lifecycle, price sorting and best-price promotion, same-price REPLACE FIFO priority, and rejected-event atomicity. The vector runner also checks that expected snapshots are internally consistent: order/level membership, per-level aggregate quantities and counts, sorted side-specific prices, active counts, best bid, best ask and spread.

See [`m0_3_semantic_vectors.md`](m0_3_semantic_vectors.md) for the vector format, scenario catalogue and execution commands.

## 4. Acceptance boundary

M0.3 is accepted at the Python verification layer. The directed REF suite and semantic-vector suite are software-oracle evidence. REF-013 has directed coverage for INV-001 through INV-020, and REF-015 deterministic randomized replay is covered by the RND suite. The final review record is [`m0_3_acceptance_review.md`](m0_3_acceptance_review.md). No RTL, AXI DMA, synthesis, timing-closure or physical Arty Z7-20 verification is established by these software tests.
