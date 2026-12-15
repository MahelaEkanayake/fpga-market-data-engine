# Python Reference Engine — Architecture

## Purpose

The reference engine is an independent functional oracle for the displayed
order book. It is implemented with Python dictionaries and lists. It must not
copy the RTL's DDR record layout, BRAM bucket tables, hash chains, linked-list
pointers or forwarding buffers.

## Module responsibilities

| Module | Responsibility |
|---|---|
| `events.py` | Normalized event fields, six supported event codes, reserved-zero event fields, result statuses and error classifications |
| `model.py` | Order records, price-level FIFO membership, event application, queries and deterministic snapshots |
| `invariants.py` | Independent structural consistency checks |
| `__init__.py` | Public package exports |

The existing `README.md` in this directory is preserved. This document adds the
implementation-level architecture without replacing it.

## Logical state

The model keeps two primary structures:

- `_orders`: order reference number -> immutable `Order` record.
- `_price_levels`: `(Side, price)` -> FIFO list of order reference numbers.

The price-level aggregate quantity and order count are derived from the order
records. This is intentional: Python should independently calculate expected
aggregates rather than mirror cached RTL fields.

BUY and SELL levels at the same numeric price are different keys. Snapshot
output sorts BUY levels descending and SELL levels ascending. FIFO order is
represented by list order, with the oldest order at index zero.

## Operations implemented

| Event | Behaviour |
|---|---|
| `ADD` | Add an order and append its ID to the destination FIFO |
| `EXECUTE` | Reduce remaining quantity; remove the order if fully executed |
| `EXECUTE_WITH_PRICE` | Same displayed-book reduction as EXECUTE; execution price does not change resting price |
| `CANCEL` | Reduce remaining quantity; remove the order if fully cancelled |
| `DELETE` | Remove the entire remaining order quantity |
| `REPLACE` | Remove old ID, inherit its side, use new price/quantity/new ID and append at destination FIFO tail |

`TRADE` (`0x07`) and `TRADE_REVERSAL` (`0x08`) are rejected by the book-only
model as unsupported event types; directed tests confirm that the displayed
book snapshot is unchanged. Trade-statistics calculations are outside the
project scope. Event acceptance/publication/retirement is implemented in the
future FPGA pipeline, not in this single-threaded software oracle.

## Validation and atomicity

All normalized fields are width/type checked, then event-specific fields are
validated before book mutation. A semantic rejection leaves the logical book
snapshot unchanged. A true configured order/price-level capacity exhaustion
returns `CAPACITY_FAULT` and marks the book invalid, as required by the
selected project policy. `reset()` represents explicit reinitialization; it
clears all state and restores `BOOK_VALID`.

The Python model is single-threaded and has no hardware-style temporary
resource-busy state. Temporary AXI/forwarding pressure and backpressure are
verified in RTL, not simulated as Python capacity faults.

## Limits

This package is a software reference model, not the FPGA implementation. It
does not model cycle timing, concurrent AXI operations, event tracking,
forwarding, DDR hazards, DMA, trade-statistics, trade-contribution reports
or Match Number ledger processing. Those features are outside this project scope, not separate verification stages.
