# M0.3 — Independent Python Reference Model

**Status:** M0.3 is passed and accepted at the Python verification layer. The six-operation reference engine has 78 directed REF tests; the versioned semantic-vector set has four scenarios and 30 complete per-event checkpoints; RND replays three fixed seed/length streams (11,100 events) with 12 complete snapshots; and M0.3.5 PROT/INV/REF traceability has completed formal review through TRACE. See [`m0_3_acceptance_review.md`](m0_3_acceptance_review.md) for the acceptance record and evidence boundary.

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

`check_invariants()` verifies the following structural rules:

| Code | Invariant |
|---|---|
| INV-001 | Active-order capacity is not exceeded. |
| INV-002 | Price-level capacity is not exceeded. |
| INV-003 | Order-table key agrees with a valid order ID. |
| INV-004 | Active order IDs are positive unsigned 64-bit integers. |
| INV-005 | Remaining quantities are positive unsigned 32-bit integers. |
| INV-006 | Display prices are positive unsigned 32-bit integers. |
| INV-007 | Order side is BUY or SELL; Boolean values are not accepted as sides. |
| INV-008 | Every price-level key is a two-element tuple. |
| INV-009 | Price-level side is BUY or SELL; Boolean values are not accepted as sides. |
| INV-010 | Price-level price is a positive unsigned 32-bit integer. |
| INV-011 | Active price levels are not empty. |
| INV-012 | An order ID does not occur twice within one FIFO queue. |
| INV-013 | Every FIFO reference names an active order. |
| INV-014 | Each queued order agrees with its containing side and price. |
| INV-015 | An order is not referenced by more than one FIFO queue. |
| INV-016 | Order-table membership and price-level membership are identical. |
| INV-017 | Best bid agrees with the highest valid BUY level. |
| INV-018 | Best ask agrees with the lowest valid SELL level. |
| INV-019 | Every active-order entry has a structurally valid order record. |
| INV-020 | Every price-level entry has a valid FIFO list and valid order references. |

Integer-valued structural fields reject Boolean values even though `bool` subclasses `int` in Python. The checker reports corruption without mutating or repairing the book. FIFO priority is additionally checked by directed and semantic-vector event sequences.

## Verification

The directed REF runner currently contains 78 Python tests. The independent `SEM` suite loads `verification/vectors/reference_model_vectors/semantic_order_book_v1.json`, validates its schema and normalized events, replays four versioned scenarios, and compares the expected result and complete book snapshot after each of 30 events. See [`m0_3_semantic_vectors.md`](m0_3_semantic_vectors.md) and [`m0_3_reference_model_requirements.md`](m0_3_reference_model_requirements.md).

M0.3 is accepted at the Python verification layer. REF-015 deterministic randomized replay is registered as RND; see `m0_3_randomized_replay.md`. Passing Python tests establish the software oracle only; they do not establish RTL, AXI/DMA integration, synthesis, timing closure or physical FPGA correctness. M0.4 shared C/SystemVerilog definitions and M0.5 verification-infrastructure acceptance remain separate milestones.
