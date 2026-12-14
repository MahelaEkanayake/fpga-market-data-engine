# M0.3.1 — Independent Reference Model Architecture Audit and Corrections

**Audit date:** 14 December 2026
**Audited source:** `fpga-market-data-engine-main(1).zip` (source export; no Git metadata)
**Reference engine:** `software/reference_engine/`
**Final directed REF result:** 68/68 tests passed
**Final unified result:** GV, GEN, NT, PROT and REF all passed after the generated-corpus correction.

## 1. Executive result

The Python reference engine's existing architecture is suitable to retain. The audit did not identify a confirmed defect in the six-operation state-transition implementation, so `software/reference_engine/model.py` was not rewritten.

The uploaded source export did contain one reproducibility defect: the checked-in M0.2 generated corpus embedded a SHA-256 digest for an earlier version of `generate_m02_vectors.py`. The current generator therefore disagreed byte-for-byte with the checked-in JSON, and the first unified regression attempt failed GEN while GV, NT, PROT and REF passed. The corpus was regenerated from the checked-in generator source, after which GEN and the full five-suite regression passed.

The audit also found specific directed-test gaps already listed in the earlier M0.3.1 review. Those gaps were reduced by adding 11 directed tests: seven new cases in `test_m03_directed_coverage.py` and four additional invariant checks in `test_invariants.py` (including the pre-existing checker tests, the new checker methods are listed below). The resulting REF runner reports 68 tests. M0.3 remains open; this correction is not a claim that semantic JSON vectors or deterministic randomized replay are complete.

## 2. Architecture review

The reference engine intentionally uses Python-native data structures rather than reproducing RTL hash chains, DDR record pools, BRAM bucket tables or forwarding buffers:

| Structure | Representation | Purpose |
|---|---|---|
| Active orders | Dictionary keyed by order ID | Stores immutable side, display price and remaining quantity |
| Price levels | Dictionary keyed by `(side, price)` | Keeps BUY and SELL levels distinct |
| FIFO priority | Ordered list of order IDs per level | Preserves arrival priority and allows explicit removal |
| Aggregates | Derived from member orders | Avoids duplicated mutable aggregate state |
| Snapshot | Deterministic sorted JSON-serializable object | Supports exact software/RTL comparison checkpoints |

`OrderBook.apply_event()` validates the full normalized event and semantic dependencies before applying a book update. Semantic rejection preserves the full logical snapshot. Configured resource exhaustion is a fail-stop `CAPACITY_FAULT` that invalidates the logical book without modifying its order/level structures; it is intentionally distinct from temporary hardware backpressure.

The six implemented displayed-book operations remain ADD, EXECUTE, EXECUTE_WITH_PRICE, CANCEL, DELETE and REPLACE. EXECUTE_WITH_PRICE reduces the resting order at its stored display price. REPLACE inherits the old side, changes the order ID and supplied price/quantity, and appends the replacement at the destination FIFO tail. Trade statistics, Match Number ledger, trade reversals and trade-contribution reporting remain outside this book-only model.

## 3. Corrective actions applied

### 3.1 M0.2 deterministic corpus repair

The uploaded JSON corpus had an embedded generator-source hash that did not match the current generator file. The initial `--check` reported:

- Expected corpus SHA-256: `9e92c5767ac3af9750575f18749bea872856e60cba6990aeb99e9ddef6d9e3c1`
- Previous checked-in corpus SHA-256: `5c2bf2291ab4c145c353451cabca32fd9714b622e56771b6c0bce01e820070df`

The corpus was regenerated using the repository's current generator. The final generator source hash is `b3d69fd1e55ab7612c1bbb035a7594ba6adf34b160bf01c6e6d5b6dae9f0012b`, and the regenerated corpus hash is `9e92c5767ac3af9750575f18749bea872856e60cba6990aeb99e9ddef6d9e3c1`.

The event values and 60-event distribution remain the versioned M0.2 corpus: 10 records for each supported operation. This is a normalized-event-profile corpus; it does not assert stateful order-book preconditions for EXECUTE/CANCEL/DELETE/REPLACE. Those preconditions belong to M0.3 semantic vectors and replay.

### 3.2 Additional directed REF coverage

New file: `verification/python/reference_model_tests/test_m03_directed_coverage.py`.

It adds executable evidence for:

- ADD accepting maximum legal order ID, price, quantity, feed sequence, timestamp and session boundaries;
- ADD rejecting negative/overflow model fields without changing the snapshot;
- FIFO head and tail DELETE, plus tail CANCEL, while other FIFO members survive;
- sorted BUY/SELL price-level insertion and best-bid/best-ask promotion after removing the best levels;
- invalid REPLACE new IDs, equal IDs, zero price/quantity, non-zero unused side and new-ID overflow;
- all 250 unsupported values in the unsigned 8-bit event-code domain, each rejected as `INVALID_EVENT_TYPE` with an unchanged snapshot;
- a seven-event mixed lifecycle that compares the complete snapshot after every event.

`test_invariants.py` was extended to detect wrong price-level membership, empty levels, simultaneous order/price-level capacity corruption, and invalid remaining quantity, price and side in deliberately corrupted order records.

No production reference-model transition code was changed by these corrections.

## 4. REF-001–REF-015 traceability after corrections

| Requirement | Evidence | Status | Remaining work |
|---|---|---|---|
| REF-001 — Empty model | `test_book_state.TestBookState.test_empty_book` | Covered | None at the current minimum |
| REF-002 — Basic order/level state | ADD and book-state tests | Covered | Reuse in semantic vectors |
| REF-003 — FIFO priority | Same-level ADD, partial update, middle removal, head/tail DELETE, tail CANCEL and REPLACE-tail tests | Covered | Persist the cases as JSON semantic vectors |
| REF-004 — Sorted levels/best prices | Sorted insertion on both sides and best-price promotion test | Covered | Persist checkpoints as JSON |
| REF-005 — ADD semantics | BUY/SELL, duplicate/invalid cases, max boundaries and under/overflow model checks | Covered | Randomized replay later broadens combinations |
| REF-006 — CANCEL semantics | Partial/full, unknown, zero, over-remaining and empty-level tests | Covered | Include in semantic vectors |
| REF-007 — DELETE semantics | Sole, middle, head and tail deletion plus unknown-ID/no-mutation tests | Covered | Include in semantic vectors |
| REF-008 — EXECUTE semantics | Partial/full, over-remaining and resting-price behaviour | Covered | Include complete snapshots in vectors |
| REF-009 — EXECUTE_WITH_PRICE | Partial/full reduction, stored display price unchanged, reserved-field checks | Covered | Include in semantic vectors |
| REF-010 — REPLACE semantics | Same/different price, destination level, FIFO tail, capacity/slot cases and named invalid-field cases | Covered | Include invalid and valid cases in semantic vectors |
| REF-011 — Unsupported codes | All 250 unsupported unsigned 8-bit codes rejected atomically | Covered | Keep PROT-009 protocol-layer coverage as separate evidence |
| REF-012 — Rejection atomicity | Full-snapshot before/after comparisons for invalid cases, including the event sequence test | Covered | Preserve as a mandatory vector property |
| REF-013 — Invariant checks | Identity, membership, duplicate/orphan references, capacity, empty level, wrong price, invalid order quantity/price/side | Partial | Add malformed key, invalid key side/price and cross-queue duplicate-corruption cases; document which best-price checks are derived from the same structure |
| REF-014 — Mixed directed sequence | Seven-event sequence with complete expected snapshot after every event | Covered | Promote the sequence to a versioned JSON vector |
| REF-015 — Deterministic randomized sequence | No saved replay-input corpus yet | Open | Specify generator/PRNG version, save exact events/seed/hash, check invariants after each event and preserve expected outputs |

M0.3 acceptance remains open because REF-013 still has checker-edge cases to add and REF-015 has no saved randomized replay corpus. A versioned semantic JSON vector schema/loader is also outstanding.

## 5. Execution results

### 5.1 Initial audit finding

On the unmodified uploaded source export:

- Python compilation: PASS
- REF: 57/57 PASS
- GV: PASS
- NT: PASS
- PROT: PASS
- GEN: FAIL because the generated corpus's embedded generator-source digest was stale.

### 5.2 Corrected source-export run

After regenerating the corpus and adding directed REF coverage:

- Python compilation: PASS
- `generate_m02_vectors.py --check`: PASS
- GEN: PASS
- GV: 7/7 PASS
- NT: 7/7 PASS
- PROT: 13/13 PASS
- REF: 68/68 PASS
- Unified M0 regression: PASS (GV, GEN, NT, PROT, REF)

The reference-model runner records Python/platform/source digest. The unified runner records Git HEAD as unavailable because this uploaded ZIP contains no `.git` directory. These are source-export execution results, not commit-bound Git evidence.

## 6. Remaining M0.3 work

1. Finish the remaining REF-013 corruption cases and keep the requirement-to-test mapping current.
2. Define a versioned semantic JSON format containing initial/setup state, ordered events, expected result/error for each event and complete expected snapshots at declared checkpoints.
3. Load and execute those vectors independently of the unit-test source code.
4. Add deterministic randomized replay with a named PRNG/algorithm version, seed, exact saved event input file, invariant checks after every event and reproducible output hashes.
5. Run and commit evidence from the user's actual clean Git checkout; the source ZIP does not provide Git provenance.

## 7. Verification boundary

All evidence in this report is Python/software-level. It does not establish RTL correctness, AXI DMA integration, synthesis, timing closure, Vivado implementation or physical Arty Z7-20 operation.
