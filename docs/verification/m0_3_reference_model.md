# M0.3 — Independent Python Reference Model

**Status:** Core implementation present. The current directed Python reference-model regression contains 68 tests. The latest execution result is recorded in `m0_progress_dashboard.md` and `verification/reports/evidence/reference_model.log`. M0.3 acceptance remains open pending full `REF-001`–`REF-015` traceability, versioned semantic JSON vectors and deterministic randomized-sequence evidence.

**Architecture audit:** [`M0.3.1 reference-model architecture audit and REF traceability`](m0_3_1_reference_model_audit.md). The audit confirms the existing model architecture is suitable to retain. Post-audit corrections regenerated the stale M0.2 corpus and expanded REF from 57 to 68 directed tests; REF-013 edge coverage, semantic JSON vectors and deterministic randomized replay remain open M0.3 work.

## Scope

This milestone provides an independent oracle for the first six
 displayed-book operations:

- `ADD` (`0x01`)
- `EXECUTE` (`0x02`)
- `EXECUTE_WITH_PRICE` (`0x03`)
- `CANCEL` (`0x04`)
- `DELETE` (`0x05`)
- `REPLACE` (`0x06`)

Normalized codes `0x07` and `0x08` are unsupported and are rejected without
changing the displayed-book state. The directed REF suite additionally checks
all 250 other unsupported values in the unsigned 8-bit event-code domain. This project does not implement trade
statistics, a Match Number ledger, trade reversals or contribution reporting.

## Representation

The model uses an order dictionary keyed by 64-bit order reference number and
a price-level mapping keyed by `(side, price)`. Each price-level value holds an
ordered list of order IDs. BUY and SELL are separate sides. The order at the
head of a queue has the oldest time priority; new ADDs and REPLACEs are
appended at the tail.

Per-level aggregate quantities and order counts are calculated from the
individual order records. The model does not duplicate aggregate state.

## Event semantics

- Partial CANCEL and execution preserve an order's FIFO position.
- Full CANCEL and full execution remove the order and remove its price level
  when that level becomes empty.
- DELETE removes all remaining quantity for the referenced order.
- REPLACE removes the original reference and creates a new reference with the
  original side, supplied new price and supplied new quantity. The new order
  is appended at the destination FIFO tail, including when the price is
  unchanged.
- EXECUTE uses the stored resting price as its effective book-side reference.
- EXECUTE_WITH_PRICE reduces the resting order at its stored display price;
  its explicit execution price does not move the order to another price level.
  Source Printable metadata does not enter the normalized event; source values do not change the displayed-book quantity effect.

## Capacity policy

Default capacities are 1,024 active orders and 1,024 active price levels; tests
may instantiate smaller capacities. A true capacity exhaustion returns
`CAPACITY_FAULT` and marks the book invalid. Temporary RTL resource contention
is not modelled by this Python engine and must result in hardware backpressure.
A REPLACE may reuse the old price-level slot when the old level becomes empty.

## Validation and outputs

`OrderBook.apply_event()` validates the complete event before mutation and
returns an `EventResult` with status, event type, feed sequence, error code and
message. Semantic rejection preserves the complete logical snapshot. A
configured expected session ID can be supplied to the model; sequence-gap and
feed-recovery policy remain the ARM/protocol layer's responsibility.

`get_snapshot()` returns a deterministic JSON-serializable representation of
all active orders, sorted BUY/SELL price levels, FIFO IDs, derived aggregates,
counts, best bid, best ask, spread and book-validity status.

## Invariants

`check_invariants()` verifies order identity, non-zero quantities, unique
membership, valid side/price agreement, non-empty price levels, capacity
bounds, and best-price calculations. FIFO priority is additionally verified
by directed event-sequence tests; a structural invariant alone cannot infer
historical time priority.

## Current verification evidence

The updated executed test suite contains 68 directed Python unit tests covering book state, the six displayed-book operations, rejection atomicity, event sequences, trade-event boundary rejection and invariants. The suite is registered as `REF` in `verification/suite_registry.json` and is included in the unified M0 regression. The 68 passing tests are not a claim that every minimum stimulus in `REF-001`–`REF-015` has been covered; the verification plan remains the acceptance checklist.

## Verification command

From the repository root:

```bash
python3 verification/python/reference_model_tests/run_reference_model_tests.py
```

The runner writes `verification/reports/evidence/reference_model.log`. A
passing Python suite proves only the reference-model tests at the software
verification layer. It does not establish RTL, DMA, Vivado or board-level
correctness.
