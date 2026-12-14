# M0.3 — Independent Python Reference Model

**Status:** The six-operation reference engine is implemented. The directed REF suite contains 68 tests. The first versioned semantic-vector set is implemented with four scenarios and 30 complete per-event state checkpoints. M0.3 remains open pending the remaining REF-013 invariant cases and deterministic randomized replay.

## Scope

This milestone provides an independent oracle for the first six displayed-book operations:

- `ADD` (`0x01`)
- `EXECUTE` (`0x02`)
- `EXECUTE_WITH_PRICE` (`0x03`)
- `CANCEL` (`0x04`)
- `DELETE` (`0x05`)
- `REPLACE` (`0x06`)

Normalized codes `0x07` and `0x08` are unsupported and are rejected without changing displayed-book state. The directed REF suite also checks all other unsupported values in the unsigned 8-bit event-code domain. Trade statistics, Match Number ledgers, trade reversals and contribution reporting are outside this book-only model.

## Representation

The model uses an order dictionary keyed by 64-bit order reference number and a price-level mapping keyed by `(side, price)`. Each price-level value holds an ordered list of order IDs. BUY and SELL are separate sides. The order at the head of a queue has the oldest time priority; new ADDs and REPLACEs are appended at the tail.

Per-level aggregate quantities and order counts are calculated from the individual order records. The model does not duplicate aggregate state.

## Event semantics

- Partial CANCEL and execution preserve an order's FIFO position.
- Full CANCEL and full execution remove the order and remove its price level when that level becomes empty.
- DELETE removes all remaining quantity for the referenced order.
- REPLACE removes the original reference and creates a new reference with the original side, supplied new price and supplied new quantity. The new order is appended at the destination FIFO tail, including when the price is unchanged.
- EXECUTE uses the stored resting price as its effective book-side reference.
- EXECUTE_WITH_PRICE reduces the resting order at its stored display price; its explicit execution price does not move the order to another price level.

## Capacity policy

Default capacities are 1,024 active orders and 1,024 active price levels; tests may instantiate smaller capacities. True capacity exhaustion returns `CAPACITY_FAULT` and marks the book invalid. Temporary RTL resource contention is not modelled by this Python engine and must result in hardware backpressure. A REPLACE may reuse the old price-level slot when the old level becomes empty.

## Validation and outputs

`OrderBook.apply_event()` validates the complete event before mutation and returns an `EventResult` with status, event type, feed sequence, error code and message. Semantic rejection preserves the complete logical snapshot. A configured expected session ID can be supplied to the model; sequence-gap and feed-recovery policy remain the ARM/protocol layer's responsibility.

`get_snapshot()` returns a deterministic JSON-serializable representation of all active orders, sorted BUY/SELL price levels, FIFO IDs, derived aggregates, counts, best bid, best ask, spread and book-validity status.

## Invariants

`check_invariants()` verifies order identity, non-zero quantities, unique membership, valid side/price agreement, non-empty price levels, capacity bounds and best-price calculations. FIFO priority is additionally checked by directed and semantic-vector event sequences.

## Verification

The directed REF runner currently contains 68 Python tests. The independent `SEM` suite loads `verification/vectors/reference_model_vectors/semantic_order_book_v1.json`, validates its schema and normalized events, replays four versioned scenarios, and compares the expected result and complete book snapshot after each of 30 events. See [`m0_3_semantic_vectors.md`](m0_3_semantic_vectors.md) and [`m0_3_reference_model_requirements.md`](m0_3_reference_model_requirements.md).

M0.3 remains open because REF-013 still has additional malformed-structure cases and REF-015 deterministic randomized replay is not yet implemented. Passing Python tests establish the software oracle only; they do not establish RTL or physical FPGA correctness.
