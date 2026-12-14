# M0.3.1 — Independent Reference Model Architecture Audit

**Audit date:** 14 December 2026  
**Audit scope:** Existing Python reference engine, architecture contract, REF-001–REF-015 catalogue, directed tests and current host-side regression.  
**Baseline:** `fpga-market-data-engine-main-audited.zip` (source export; no Git metadata included).  
**Result:** M0.3.1 architecture/contract documentation is implemented and consistent with the inspected model. The model's current 57 directed tests pass. M0.3 overall remains open because several REF catalogue cases are only partially covered and semantic JSON vectors / deterministic randomized replay are not implemented.

## 1. Executive assessment

The reference engine is a suitable independent software oracle foundation. It uses Python-native dictionaries and ordered FIFO lists rather than copying the intended RTL hash chains, DDR records, BRAM bucket tables or forwarding buffers. The model represents one selected instrument's displayed book and implements the six agreed book-changing operations.

No confirmed functional defect was found in the six-operation state-transition code during this audit. The 57 directed reference tests passed, and the full active M0 regression passed from the extracted source export.

The main findings are verification-completeness gaps, not a reason to redesign the model:

1. FIFO tests exercise insertion, partial updates and middle/singleton removals, but do not explicitly remove the head and tail while other queue members survive.
2. Sorted price-level tests prove ordering for a small set of levels, but do not explicitly cover head/middle/tail insertion and deletion with best-price promotion on both sides.
3. The REF model suite rejects `0x07` and `0x08`, but does not directly test other unknown normalized event codes. PROT-009 checks unsupported codes at the independent protocol-oracle and serializer layers, not through `OrderBook.apply_event()`.
4. Invalid REPLACE field cases are exercised through PROT-011's model-boundary checks, but are not clearly represented as named REF operation tests.
5. The mixed sequence test checks invariants after each event, but compares only a limited final summary rather than a complete expected snapshot after every event.
6. REF-015 deterministic randomized replay is not implemented. Versioned order-book semantic JSON vectors are also absent.

## 2. Architecture review

### 2.1 Inputs and event contract

`software/reference_engine/events.py` defines:

- `NormalizedEvent`, carrying the 12 normalized event fields as Python integers.
- The six supported `EventType` values: ADD, EXECUTE, EXECUTE_WITH_PRICE, CANCEL, DELETE and REPLACE.
- BUY/SELL `Side` values.
- `EventStatus`, `EventError` and `EventResult` for application outcomes.

`OrderBook._validate_event()` checks integer types (rejecting Boolean values), unsigned field bounds, the 48-bit source ITCH timestamp limit, reserved-zero fields, optional configured session equality and event-specific required/unused fields before mutation. Feed-sequence continuity is deliberately not enforced by the book model; the feed/protocol layer owns sequencing and filtered sequence gaps are permitted by the normalized contract.

### 2.2 State representation

`software/reference_engine/model.py` holds two primary structures:

| Structure | Key | Value | Purpose |
|---|---|---|---|
| `_orders` | 64-bit order ID | immutable `Order` | Active side, display price and remaining quantity |
| `_price_levels` | `(Side, price)` | `_PriceLevel` containing `order_ids` list | FIFO membership at that side/price |

This representation is appropriately independent of the RTL layout. BUY and SELL levels at the same numeric price are separate keys. The list's order is the model's FIFO priority.

Per-level aggregate quantity and order count are derived from member orders in `get_level()`; they are not duplicated mutable state. This avoids creating a second aggregate copy that could diverge from the reference order records. Snapshot price lists are sorted on read (BUY descending, SELL ascending).

### 2.3 Event application and atomicity

`OrderBook.apply_event()` validates the event, preflights semantic dependencies/capacity and then performs the update. The six operations are implemented as follows:

| Event | Model operation | Audit result |
|---|---|---|
| ADD | Add an immutable order record and append its ID to the target FIFO | Consistent with contract |
| EXECUTE | Reduce the referenced order or remove it at zero remaining quantity | Consistent with contract |
| EXECUTE_WITH_PRICE | Same displayed-book quantity reduction; resting display price remains unchanged | Consistent with book-only profile |
| CANCEL | Reduce the referenced order or remove it at zero remaining quantity | Consistent with contract |
| DELETE | Remove the full remaining order | Consistent with contract |
| REPLACE | Remove old ID/membership, inherit old side, insert new ID/price/quantity at destination FIFO tail | Consistent with contract |

Unknown IDs, duplicate IDs, malformed field combinations and quantity-over-remaining are rejected before book mutation. A configured active-order or price-level capacity exhaustion follows the selected fail-stop policy: the attempted event does not modify order/level structures, but the model clears logical book validity by setting `book_valid` false. This is distinct from a semantic rejection, which preserves both the logical book and validity.

A replacement may reuse the old price-level slot when the old level becomes empty. The existing tests exercise full order capacity, price-level slot reuse and the capacity-fault path when the old level remains populated.

### 2.4 Outputs and comparison boundary

`apply_event()` returns an `EventResult` containing status, event type, feed sequence, error code and message. `get_snapshot()` returns a deterministic JSON-serializable view containing:

- book validity;
- active order/price-level counts;
- best bid, best ask and spread;
- sorted BUY and SELL levels, FIFO IDs, derived aggregate quantity and order count;
- active order IDs, side, price and remaining quantity.

A caller can capture the complete snapshot immediately after any event. That is sufficient as a model comparison API, but no versioned vector-file schema or standard per-event checkpoint format currently exists. Those are M0.3.6 deliverables.

### 2.5 Invariant model

`software/reference_engine/invariants.py` checks capacity, order-key identity, positive order ID/quantity/price, legal side, well-formed/non-empty levels, unique FIFO membership, existence and side/price agreement of each membership reference, exact order-to-level membership and best bid/ask calculations.

Some properties are guaranteed by representation rather than independently stored fields:

- Aggregate quantity is derived from the order records, not cached on the level.
- Order count is the FIFO-list length, not a separate counter.
- Price-level sort order is constructed by `get_snapshot()` rather than maintained in a separate sorted linked list.
- FIFO chronology cannot be reconstructed from the current state because event timestamps/arrival order are not stored on each `Order`; chronological correctness is therefore tested with event sequences.

This is a reasonable independent software model. The future RTL must still verify its separately stored aggregate/count and sorted-list structures.

## 3. REF-001–REF-015 traceability audit

Status meanings: **Covered** means the current test evidence demonstrates the stated minimum at Python level. **Partial** means a core path is tested but one or more stated minimum stimuli/checkpoints remain missing. **Open** means no matching executable evidence was found.

| Requirement | Existing evidence | Status | Remaining gap / next action |
|---|---|---|---|
| REF-001 — Empty model construction | `test_book_state.TestBookState.test_empty_book` | Covered | Retain as initial-state baseline. |
| REF-002 — Basic order and price-level state | `test_add_buy_and_sell`, `test_same_price_add_appends_fifo`, `test_same_price_opposite_sides_are_distinct_levels`, `test_derived_aggregates_and_sorted_levels` | Covered | Add no new requirement; reuse in semantic vectors. |
| REF-003 — FIFO priority | `test_same_price_add_appends_fifo`; partial-update FIFO tests; `test_full_cancel_removes_order_and_preserves_other_ordering`; `test_delete_middle_order_unlinks_only_that_order`; `test_full_execute_removes_order`; same-price REPLACE-tail test | Partial | Explicitly remove FIFO head and tail while at least two other members survive; check survivor order after each operation. |
| REF-004 — Price ordering and best prices | `test_derived_aggregates_and_sorted_levels`, `test_one_side_can_be_empty`, `test_cancel_last_order_removes_price_level`, replacement best-bid check | Partial | Add at head, middle and tail of both sorted sides; remove current best bid/ask while a second level remains and check best-price promotion and spread. |
| REF-005 — ADD semantics | ADD BUY/SELL, same-level and opposite-side level creation, duplicate ID, zero price/quantity, invalid side width, order/level capacity fault tests | Partial | Make head/middle/worst-level insertion explicit with three or more levels; add direct model-boundary max/negative/type cases if REF is intended to own them rather than relying on GEN/PROT. |
| REF-006 — CANCEL semantics | Partial, exact full, unknown, zero, over-remaining and last-order/empty-level tests in `test_cancel.py` | Covered | Ensure all cases are included in semantic JSON vectors. |
| REF-007 — DELETE semantics | `test_delete_middle_order_unlinks_only_that_order`, `test_delete_only_order_removes_level`, unknown-ID and non-zero-quantity rejection tests | Partial | Explicitly delete FIFO head and tail with surviving queue members and check FIFO survivors. |
| REF-008 — EXECUTE semantics | Partial/full execution, aggregate update, FIFO preservation, unknown ID and over-remaining tests in `test_execute.py` | Covered | Include stored-display-price and full state in semantic vectors. |
| REF-009 — EXECUTE_WITH_PRICE semantics | Partial/full quantity reduction, resting-price unchanged, reserved-zero fields and timestamp boundary tests in `test_execute_with_price.py` | Covered | Source Printable metadata is upstream parser input and is intentionally absent from `NormalizedEvent`; preserve that boundary. |
| REF-010 — REPLACE semantics | Same-price/different-price, destination existing/new level, new ID, unknown old ID, duplicate new ID, slot reuse and capacity-fault tests in `test_replace.py`; malformed event cases also reach model through PROT-011 | Partial | Add named REF tests for zero/equal new ID and zero price/quantity; compare complete snapshots and FIFO at every affected level. |
| REF-011 — Unsupported normalized codes | `test_trade_event_is_rejected_without_displayed_book_mutation`, `test_trade_reversal_is_rejected_without_displayed_book_mutation`; PROT-009 checks other unknown codes in the protocol oracle/serializer | Partial | Add direct `OrderBook.apply_event()` cases for zero and representative unknown codes (for example `0x09` and `0xFF`) and assert unchanged snapshots. |
| REF-012 — Invalid-event atomicity | Direct duplicate/unknown/quantity-overrun/invalid-field tests; PROT-011 sends 30 malformed event cases through the reference model and verifies snapshot preservation | Covered | Keep a single helper for full-snapshot comparison; semantic vectors should make the same assertion explicit. |
| REF-013 — Invariant checks | Mixed-operation invariant checks and deliberate orphan/unknown/duplicate-reference corruption tests | Partial | Add checker-negative tests for wrong side/price membership, empty level, invalid order fields, capacity corruption and invariant coverage of best-price/spread snapshot values. Document derived aggregate/count and sorted output as representation-enforced properties. |
| REF-014 — Mixed directed sequence | `test_two_sided_book_lifecycle`, `test_invariants_hold_after_mixed_operations`, FIFO and rejection sequence tests | Partial | Current sequence checks invariants per event but does not compare a complete expected snapshot after every event. Add a versioned sequence with per-event status/error and full expected snapshot checkpoints. |
| REF-015 — Deterministic randomized sequence | No seeded REF sequence generator or saved replay input found | Open | Add a specified deterministic PRNG/algorithm, saved seed and exact event input file, invariant checks after every event, and reproducible expected-state output. |

## 4. Specification/implementation boundary decisions reviewed

The following choices are consistent across the reference model and the reviewed project documents:

- One selected instrument / one logical displayed book is in scope.
- Exactly six normalized operations change displayed-book state.
- `execution_price`, `match_number` and `event_flags` remain reserved-zero in this book-only profile.
- EXECUTE obtains the resting display price from the active order record.
- EXECUTE_WITH_PRICE changes displayed quantity but does not move the order to the execution price; source Printable/Match metadata is upstream and discarded from the normalized book-only profile.
- REPLACE inherits the original order side and receives a new ID and FIFO priority, including for same-price replacement.
- The model does not enforce feed sequence continuity; ARM/feed protocol logic owns source sequencing, recovery and permitted filtered gaps.
- Configured resource exhaustion is a fail-stop capacity fault, not temporary hardware backpressure. The Python model does not represent transient AXI/forwarding contention.
- The model does not implement trade statistics, Match Number ledger, trade reversals or contribution reporting.

No conflict was found between the default model capacities (1,024 orders / 1,024 price levels) and `order_book_design.md` initial capacity table.

## 5. Audit execution evidence

Executed from the extracted source export:

```text
Python reference-model regression: PASSED
Tests run: 57
Failures: 0
Errors: 0

M0 active-suite regression: PASSED
GV: PASS
GEN: PASS
NT: PASS
PROT: PASS
REF: PASS
```

The unified run produced source/design/vector manifest SHA-256:

`5c9d30f4f7339595ddc920729d74864f15b178642a9b7edeae21e151b29b91c9`

**Provenance limitation:** the uploaded baseline is a ZIP source export without `.git`. The audit runner therefore records Git HEAD as unavailable. This confirms source-export test execution, not a commit-bound run from the user's local Git checkout.

No Python model source or existing test source was changed during this M0.3.1 audit. The reference-model runner regenerated evidence only in the isolated audit copy.

## 6. Recommended implementation order after M0.3.1

1. **Close directed coverage gaps:** add FIFO head/tail removal, sorted-level head/middle/tail insertion, best-price promotion, invalid REPLACE and unknown normalized-code model tests. Make the REF matrix trace to exact test method names.
2. **Add semantic JSON vectors:** define a versioned schema and loader. Each case should include case ID, schema version, initial/setup state, ordered events, expected result/error for every event and a complete expected logical snapshot after every event or declared checkpoint. Include invalid-event atomicity cases.
3. **Add deterministic randomized replay:** specify and version the PRNG/selection algorithm; save seed, exact event sequence, generator version and input hash. Record results and run invariants after every event. A failure must be reproducible from the saved input file, not merely from an undocumented seed.
4. **Close REF-001–REF-015 traceability:** mark each requirement Covered only when its minimum stimulus and expected result are linked to executable evidence; otherwise retain Partial/Open or record an approved waiver.
5. **Commit-bound acceptance:** run the full regression from a clean Git checkout and record the exact commit, Python version, vector hashes, seed/input hashes and evidence hashes.

## 7. M0.3.1 conclusion

M0.3.1's contract and architecture definition is implemented. The existing architecture is suitable to retain; no redesign is justified by this audit. The next engineering action should be to close the directed REF-003/004/005/007/010/011/013/014 gaps, then build semantic JSON checkpoints and deterministic randomized replay for REF-015. M0.3 must remain open until the complete catalogue is covered and reproducible evidence is committed.

This audit is Python/software verification only. It does not claim RTL, AXI DMA, synthesis, timing or Arty Z7-20 board verification.
