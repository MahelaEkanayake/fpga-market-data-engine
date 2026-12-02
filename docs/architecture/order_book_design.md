
# Order Book Design

**Project:** FPGA-Accelerated Real-Time Financial Market Data Processing Engine  
**Document:** `order_book_design.md`  
**Version:** 0.1  
**Status:** Initial design draft — data structures and implementation choices are not frozen  
**Target hardware:** Digilent Arty Z7-20 / AMD-Xilinx Zynq-7020  
**RTL language:** SystemVerilog

---

## Document Control

| Item | Description |
|---|---|
| Purpose | Define the logical order-book model, data structures, update operations, memory requirements and verification approach. |
| Initial instrument count | One |
| Initial active-order capacity | 1,024 orders |
| Stretch active-order capacity | 4,096 orders |
| Order representation | Individual-order level, with separate BUY and SELL sides |
| Processing order | Apply accepted events in feed order |
| Related documents | `system_requirements.md`, `market_data_protocol.md`, `hardware_architecture.md`, `arm_fpga_interface.md`, `verification_plan.md` |

### Status conventions

This document distinguishes the following:

- **Requirement:** Behaviour required by the System Requirements Document (SRD).
- **Protocol-defined behaviour:** Event semantics defined by `market_data_protocol.md` for Nasdaq TotalView-ITCH 5.0.
- **Proposed design:** A candidate architecture to be evaluated and verified.
- **Open decision:** A choice that must be resolved before RTL implementation is frozen.
- **Measured result:** A value obtained from simulation, synthesis, implementation or board testing. No performance result in this initial draft is a measured result.

## 1. Purpose

The purpose of this document is to define how the FPGA represents and maintains the displayed order book for the selected financial instrument.

The order book is reconstructed by applying normalized market-data events in the order supplied by the ARM Processing System (PS). It stores individual active orders, organizes them by BUY and SELL side and price, and maintains the information required to calculate best bid, best ask and market depth.

This document focuses on order-book state. Trade statistics, including executed volume and VWAP, are related processing functions but are treated as separate state because the protocol assigns some trade events and broken-trade handling to a separate ARM–FPGA workflow.

The initial goal is a functionally correct design for 1,024 active orders. The architecture should be evaluated for extension to 4,096 active orders before committing to a final memory structure.

## 2. Requirements and Design Constraints

The following requirements are derived from `system_requirements.md` v0.2 and `market_data_protocol.md` v0.5.

| ID | Requirement or constraint | Source |
|---|---|---|
| OB-R01 | Support one selected financial instrument in the initial implementation. | SRD §2.2 |
| OB-R02 | Maintain individual active orders, not only aggregated price-level quantities. | SRD §2.2 |
| OB-R03 | Maintain separate BUY and SELL collections. | SRD §2.2, FR-08 |
| OB-R04 | Enforce unique active order reference numbers. | SRD §2.2, FR-05, data-integrity requirements |
| OB-R05 | Preserve price ordering on each side. | SRD FR-15 |
| OB-R06 | Preserve the applicable time ordering of orders at the same price. | SRD FR-16 |
| OB-R07 | Support at least 1,024 active orders initially. | SRD §2.2 and §8 |
| OB-R08 | Evaluate an extension to 4,096 active orders. | SRD §8 |
| OB-R09 | Support ADD, EXECUTE, EXECUTE_WITH_PRICE, CANCEL, DELETE and REPLACE according to the normalized event contract. | Protocol §5, §6 and §9 |
| OB-R10 | Update market depth from remaining order quantities at each price level. | SRD FR-20 |
| OB-R11 | Derive best bid from the highest active BUY price and best ask from the lowest active SELL price. | SRD FR-17 and FR-18 |
| OB-R12 | Use integer price representation in the processing path; do not use floating-point price comparisons. | Protocol §4.3 and §6.5 |
| OB-R13 | Apply accepted normalized events in feed order. | Protocol §7 and §9 |
| OB-R14 | Reject invalid events without partially modifying order-book state. | SRD FR-04 to FR-07 and data-integrity requirements |
| OB-R15 | Expose order-book validity and relevant processing errors to the host. | SRD FR-25 to FR-35 |

### 2.1 Scope boundary

The FPGA order-book engine reconstructs displayed market state. It is not a matching engine and does not accept customer orders or execute trades between buyers and sellers.

### 2.2 Single-instrument assumption

The initial event contract omits an instrument identifier because the ARM filters the feed to one selected instrument before forwarding normalized events to the FPGA. Supporting multiple instruments concurrently would require an event-interface and storage-architecture extension.

## 3. Order-Book Semantics

### 3.1 Two sides of the book

The order book contains two logically separate sides:

- **BUY side (bid side):** Orders are ranked by price from highest to lowest. The highest active BUY price is the best bid.
- **SELL side (ask side):** Orders are ranked by price from lowest to highest. The lowest active SELL price is the best ask.

When both sides contain at least one active order:

\[
\text{Spread} = \text{Best Ask} - \text{Best Bid}
\]

If either side is empty, its best price and the spread must be reported as unavailable using the validity/status mechanism defined by the interface.

### 3.2 Individual orders and price levels

An individual order is identified by its 64-bit Order Reference Number. It has a side, display price and remaining displayed quantity.

A price level groups all active orders with the same side and price. Its aggregate quantity is the sum of the remaining quantities of the orders at that level.

The design must retain individual order records even when it maintains aggregated price-level quantities. A cancellation or execution identifies a particular order, so an aggregate-only book is insufficient.

Example:

| Order ID | Side | Price | Remaining quantity |
|---:|---|---:|---:|
| 1001 | BUY | 100.0000 | 500 |
| 1002 | BUY | 101.0000 | 200 |
| 1003 | BUY | 100.0000 | 300 |

The BUY-side price levels are:

| Price | Aggregate quantity | Orders at level |
|---:|---:|---:|
| 101.0000 | 200 | 1002 |
| 100.0000 | 800 | 1001, 1003 |

Orders at the same price must remain in the applicable feed/time order. The example order list is illustrative; the actual order queue is determined by the order in which valid events are applied and the selected feed's priority rules.

### 3.3 Price representation

ITCH `Price (4)` is an unsigned 32-bit integer with four implied decimal places. The FPGA stores and compares the integer representation. For example, raw value `1005000` represents `100.5000`.

The RTL must not convert prices to binary floating point. Decimal formatting is a host/display responsibility.

### 3.4 Quantity representation

The normalized event quantity is an unsigned 32-bit value. It represents the event quantity, such as added shares, executed shares or cancelled shares, depending on event type.

Price-level aggregate quantities may need more than 32 bits because they sum quantities from multiple active orders. The provisional aggregate width is calculated in Section 8.

## 4. Normalized Events and Order-Book Effects

The ARM parses MoldUDP64 and ITCH, filters the selected instrument, and sends normalized events to the FPGA. The FPGA does not parse raw UDP, MoldUDP64 or raw ITCH messages in the initial architecture.

The event names below follow the project-defined event codes in `market_data_protocol.md` §9.4. They are not necessarily the original ITCH message-type characters.

| Normalized event | ITCH source | Order-book effect | Trade-statistics effect |
|---|---|---|---|
| `ADD` | `A` / `F` | Create a displayed order. | No contribution by itself. |
| `EXECUTE` | `E` | Reduce the referenced order's remaining quantity. | FPGA resolves effective price from the resting order and reports the contribution to ARM. |
| `EXECUTE_WITH_PRICE` | `C` | Reduce the referenced order's remaining quantity. | Include or exclude according to the Printable flag and protocol policy. |
| `CANCEL` | `X` | Reduce remaining quantity by the cancelled amount. | No trade contribution. |
| `DELETE` | `D` | Remove all remaining quantity for the referenced order. | No trade contribution. |
| `REPLACE` | `U` | Remove the old order reference and create the replacement using the new reference, price and quantity; side is inherited. | No trade contribution by itself. |
| `TRADE` | `P` | No displayed-order update. | Update trade statistics according to the protocol policy. |
| `TRADE_REVERSAL` | `B` | No displayed-order update. | Reverse a previously included trade contribution through the ARM-coordinated workflow. |

`Q` Cross Trade is recognized and sequenced by the ARM but is not forwarded as a normal order-book update or included in the initial trade analytics. ITCH `S`, `R` and `H` messages are handled by the ARM control/state path rather than the ordinary FPGA order-book event path.

### 4.1 Important distinction: CANCEL, DELETE and REPLACE

The initial ITCH mapping does not use one generic `MODIFY` operation for all changes:

- `CANCEL` (`X`) reduces the remaining displayed quantity by the specified cancelled quantity.
- `DELETE` (`D`) removes the entire remaining order quantity.
- `REPLACE` (`U`) removes the old order reference and creates a replacement under a new reference number.

This distinction must be preserved in the RTL and testbench.

### 4.2 Trade state is separate from displayed order state

`TRADE` and `TRADE_REVERSAL` do not update the displayed order book. They affect trade-statistics state. The FPGA must report the required execution contribution for `EXECUTE` to the ARM, and the ARM maintains the Match Number ledger used for later broken-trade handling.

`BOOK_VALID` and `TRADE_STATS_VALID` should be treated as distinct status concepts. A trade-statistics ledger error does not automatically imply that the displayed order book is wrong; the exact status transition must follow the protocol and interface specifications.

## 5. Logical Data Model

This section defines the information the design must represent. The physical memory organization remains a proposed design until verified in RTL and Vivado.

### 5.1 Order record

Each active order requires, at minimum:

| Field | Provisional width | Purpose |
|---|---:|---|
| Order Reference Number | 64 bits | Unique identifier of the active order. |
| Price | 32 bits | Integer Price (4) display price. |
| Remaining quantity | 32 bits | Current displayed quantity remaining. |
| Side | 1 bit | BUY or SELL. |
| Active/valid state | 1 bit | Indicates whether the slot contains an active order. |
| Price-level slot | Index width | Identifies the price level containing this order. |
| Previous order slot | Index width | Previous order in the same price-level queue. |
| Next order slot | Index width | Next order in the same price-level queue. |

The three slot pointers support removal and insertion within a price-level queue without searching the entire queue. A null/sentinel index is required for missing links. The exact index encoding is provisional.

### 5.2 Price-level record

Each active price level requires, at minimum:

| Field | Provisional width | Purpose |
|---|---:|---|
| Price | 32 bits | Price identifying this level. |
| Side | 1 bit | BUY or SELL. |
| Aggregate remaining quantity | 42 bits initially; 44 bits for stretch capacity | Sum of all active order quantities at this side and price. |
| Head order slot | Index width | Oldest order in the level's queue. |
| Tail order slot | Index width | Newest order in the level's queue. |
| Previous price-level slot | Index width | Adjacent level in the side's sorted price list. |
| Next price-level slot | Index width | Adjacent level in the side's sorted price list. |
| Active/valid state | 1 bit | Indicates whether the price-level slot is active. |

There can be no more distinct active price levels than active orders. Therefore, a fixed table with a maximum of `ORDER_CAPACITY` price-level slots is sufficient for this single-instrument model, subject to the selected implementation.

### 5.3 Order-ID lookup index

The FPGA needs to locate an order using its 64-bit Order Reference Number. A candidate lookup index maps:

`Order Reference Number -> Order table slot`

A BRAM-based hash table is a candidate because the feed order reference is 64 bits and a direct dense array indexed by the raw identifier is not justified by the current requirements.

The hash function, table size, collision resolution, deletion/tombstone handling and maximum probe count are open implementation decisions.

### 5.4 Price-level lookup index

The FPGA also needs to find a price level using `(side, price)`. A candidate index maps:

`(side, price) -> Price-level table slot`

This lookup allows an ADD or REPLACE to find an existing price level or determine that a new level must be allocated. A separate sorted structure is still required to maintain price priority and identify the best price.

The price lookup mechanism and its consistency with the sorted price-level structure are open decisions.

### 5.5 Free-slot management

The order table and price-level table need a way to allocate unused slots and return slots after deletion. A free-list or free-bitmap implementation is a candidate. The allocator must detect full conditions and must never allocate a slot that is still referenced by an active order, price level or lookup entry.

## 6. Proposed Physical Organization

The following is a candidate organization for evaluation, not a frozen implementation decision.

```text
                       Normalized Event Stream
                                |
                                v
                       Event Validation
                                |
                                v
                     Ordered Event Controller
                                |
              +-----------------+-----------------+
              |                                   |
              v                                   v
       Order-ID Lookup                     Price-Level Lookup
       Order ID -> Slot                    (Side, Price) -> Slot
              |                                   |
              v                                   v
        Order Table                         Price-Level Table
        (BRAM candidate)                    (BRAM candidate)
              |                                   |
              +-----------------+-----------------+
                                |
                                v
                       Book State Update
                                |
                                v
                 Best Bid / Best Ask / Depth
```

### 6.1 Order table

A fixed-capacity array of order slots is proposed. The order-ID index finds the slot; the order table stores the current order attributes and its links in the per-price-level queue.

### 6.2 Price-level table

A fixed-capacity array of price-level slots is proposed. Each level stores its side, price, aggregate quantity and the head/tail order pointers for that price.

### 6.3 Separate sorted price lists

The candidate model maintains one sorted list of active price levels for BUY and another for SELL:

- BUY levels: descending price order, highest price at the head.
- SELL levels: ascending price order, lowest price at the head.

With the list kept sorted, the best bid and best ask are available from the corresponding head entries. Insertion of a newly created price level must place it at the correct position. The mechanism for finding that position is not yet selected.

### 6.4 FIFO order queue at each price level

Each price level has a queue of individual orders. The head is the oldest order at that level and the tail is the newest, according to the order in which the protocol-defined priority events are applied.

A newly accepted ADD is appended at the tail. Partial execution and partial cancellation reduce quantity without changing the order's relative position unless the feed's rules specify otherwise. Removal unlinks the order from the queue.

The exact priority treatment of `REPLACE` must be confirmed against the selected protocol semantics. The implementation must not assume that a replacement retains the original queue position unless the protocol explicitly says so.

## 7. Order-Book Operations

All operations below are applied in feed order. The controller must validate the operation before modifying state so that a rejected event cannot leave a partially updated book.

### 7.1 ADD

Input: order ID, side, price and quantity.

Proposed processing sequence:

1. Validate event type, side, price and non-zero quantity according to the event contract.
2. Confirm that the order ID is not already active.
3. Confirm that an order slot is available.
4. Find the `(side, price)` level or allocate a new level.
5. Allocate an order slot and initialize its fields.
6. Insert the order into the tail of the level's FIFO queue, subject to the applicable priority rule.
7. Add the order to the order-ID lookup index.
8. Increase the price-level aggregate quantity.
9. Update active-order count and relevant status/counters.
10. If a new price level was created, insert it into the correct sorted side structure and update best-price state.

If any required validation or allocation fails, reject the event without partially changing the book.

### 7.2 EXECUTE

Input: order ID and executed quantity. The inbound normalized execution-price field is zero for `EXECUTE`; the FPGA obtains the effective price from the stored resting order.

Proposed processing sequence:

1. Find the order using the order-ID index.
2. Reject the event if the order does not exist.
3. Check that executed quantity does not exceed remaining quantity.
4. Capture the resting order's price for the trade-contribution report.
5. Subtract executed quantity from the order's remaining quantity and the level's aggregate quantity.
6. If remaining quantity becomes zero, unlink and remove the order and its lookup entry.
7. If the level becomes empty, remove the price level from its lookup and sorted side structure.
8. Report the accepted execution contribution to the ARM using the interface contract.
9. Update best bid/ask and related status if a price level was removed.

The trade-contribution report and its completion/ordering semantics are specified in `market_data_protocol.md` and `arm_fpga_interface.md`.

### 7.3 EXECUTE_WITH_PRICE

This event has the same displayed-book quantity effect as `EXECUTE`: reduce the referenced resting order by the executed quantity and remove it if the remaining quantity becomes zero.

The explicit execution price in the normalized event is used for trade statistics only when the Printable flag and protocol policy require inclusion. A non-printable execution still changes the displayed order quantity but must not contribute to ordinary volume/VWAP statistics.

### 7.4 CANCEL

Input: order ID and cancelled quantity.

Proposed processing sequence:

1. Find the active order.
2. Reject if the order does not exist.
3. Reject if the cancelled quantity is invalid or exceeds the remaining quantity.
4. Subtract the cancelled quantity from the order and its price-level aggregate quantity.
5. If the remaining quantity becomes zero, unlink and remove the order and its lookup entry.
6. If the price level becomes empty, remove it from the side structure and price lookup.
7. Update active-order count and best-price state as needed.

Cancellation is not a trade and must not increase executed volume or VWAP accumulators.

### 7.5 DELETE

Input: order ID.

Proposed processing sequence:

1. Find the active order.
2. Reject if it does not exist.
3. Subtract the order's entire remaining quantity from its price-level aggregate.
4. Unlink the order from its price-level queue.
5. Remove its order-ID lookup entry and release the order slot.
6. If the level becomes empty, remove and release the price-level slot.
7. Update active-order count and best-price state as needed.

DELETE is not a trade execution.

### 7.6 REPLACE

Input: old order ID, new order ID, new price and new quantity. The side is inherited from the old order according to the normalized event contract.

The operation must be treated as replacement of the old reference, not as a generic in-place quantity modification.

Proposed safe sequence:

1. Find and validate the old active order.
2. Confirm that the new order ID is not already active.
3. Validate new price and quantity.
4. Determine whether the target price level exists or whether a new level slot is required.
5. Reserve all required resources before committing changes.
6. Remove the old order from its old price level and order-ID index.
7. Create the replacement order under the new ID using the inherited side and new price/quantity.
8. Insert the new order according to the protocol-defined priority treatment.
9. Update affected aggregate quantities, level structures and best-price state.

The implementation should make the replacement atomic from the point of view of externally visible book state. If validation or resource reservation fails, it must not leave only half of the replacement applied.

**Open priority question:** Confirm the exact time-priority treatment of ITCH `U` replacement against the selected official feed specification before finalizing queue placement.

### 7.7 TRADE and TRADE_REVERSAL

These events do not modify the displayed order book. They update separate trade-statistics state according to the trade contribution and Match Number ledger workflow defined in `market_data_protocol.md`.

The order-book controller must not accidentally treat them as ADD, CANCEL, EXECUTE or DELETE operations.

## 8. Capacity and Memory Estimates

This section provides a first-order storage estimate to assess whether BRAM-resident order-book state is plausible. These calculations are not Vivado implementation results.

### 8.1 Order-table minimum storage

The protocol requires the following core order fields:

| Field | Width |
|---|---:|
| Order Reference Number | 64 bits |
| Price | 32 bits |
| Remaining quantity | 32 bits |
| Side | 1 bit |
| **Core total** | **129 bits** |

Adding one active/valid bit gives 130 bits per order before queue links, level pointers, lookup metadata, alignment or memory banking.

| Capacity | 130-bit record storage |
|---:|---:|
| 1,024 orders | 133,120 bits = 16.25 KiB |
| 4,096 orders | 532,480 bits = 65 KiB |

These are only the base order records. They are not the total order-book memory requirement.

### 8.2 Aggregate quantity width

A price level sums the remaining quantities of all orders at that side and price. Each order quantity is 32-bit unsigned.

For a capacity of \(N\) orders, a safe upper-bound width for the sum is:

\[
W_{aggregate} = 32 + \lceil \log_2(N) \rceil
\]

For the project's power-of-two capacities:

| Capacity | Aggregate quantity width |
|---:|---:|
| 1,024 | 42 bits |
| 4,096 | 44 bits |

This bound assumes every active order could have the maximum 32-bit unsigned quantity. The implementation may use a narrower field only if the requirements explicitly establish a tighter maximum and verification enforces it.

### 8.3 Index width

For a table with `N` usable entries and one reserved null/sentinel index, use the provisional width:

\[
W_{index} = \lceil \log_2(N+1) \rceil
\]

| Capacity | Index width |
|---:|---:|
| 1,024 | 11 bits |
| 4,096 | 13 bits |

The exact sentinel encoding must be consistent across order records, price-level records, queues and free-slot management.

### 8.4 Illustrative candidate-structure estimate

For an initial feasibility estimate only, assume:

- One fixed order table with `N` entries.
- One fixed price-level table with `N` entries.
- One order-ID open-addressing index with `2N` entries.
- One `(side, price)` open-addressing index with `2N` entries.
- Two state bits per hash entry to distinguish empty, occupied and deleted/tombstone states.
- Index widths and aggregate quantity widths as defined above.

The resulting packed-bit estimates are:

| Structure | 1,024-order baseline | 4,096-order stretch |
|---|---:|---:|
| Order table | 20.375 KiB | 84.5 KiB |
| Price-level table | 15 KiB | 65 KiB |
| Order-ID index | 19.25 KiB | 79 KiB |
| Price-level index | 11.5 KiB | 48 KiB |
| **Illustrative total** | **66.125 KiB** | **276.5 KiB** |

The estimate includes the proposed link/index fields described in Sections 5.1–5.4, but excludes input/output FIFOs, DMA staging, trade statistics, control registers, recovery buffers, memory-port replication, ECC, physical BRAM width/depth packing overhead and other implementation-specific storage.

This estimate suggests that a BRAM-resident order book is worth investigating for both the baseline and stretch capacities. It does **not** prove that the design will fit or meet timing. Vivado synthesis and implementation reports must establish actual BRAM primitive usage and other resource costs.

### 8.5 Proposed memory placement

| Data | Initial placement candidate | Reason |
|---|---|---|
| Active order records | PL BRAM | Bounded initial capacity and frequent FPGA access. |
| Price-level records | PL BRAM | Local access for aggregation and best-price maintenance. |
| Order-ID lookup index | PL BRAM | Avoid repeated external-memory searches. |
| Price-level lookup index | PL BRAM | Locate existing price levels. |
| Event FIFOs | PL BRAM or suitable FPGA FIFO resources | Absorb burst and rate differences. |
| ARM Match Number ledger | DDR3 in PS memory space | Required by the protocol's ARM-owned ledger design. |
| DMA input/output staging buffers | DDR3 | Bulk PS–PL data movement. |
| Test datasets and persistent logs | microSD/host storage as appropriate | Persistent development data, not active order-book memory. |

**Current recommendation:** Investigate BRAM as the primary storage for the initial active order book. Do not add a BRAM cache in front of a DDR3-resident book by default. First measure whether the complete bounded book and indexes fit efficiently in BRAM. DDR3 remains important for ARM memory, the Match Number ledger, DMA buffers and larger future workloads.

## 9. Lookup and Price-Ordering Alternatives

### 9.1 Order-ID lookup alternatives

| Approach | Advantages | Disadvantages / questions |
|---|---|---|
| Linear scan | Simple data model and control logic. | Up to `N` comparisons; serialized scan may not meet throughput targets. |
| Direct indexing | Potentially very fast. | Raw order IDs are 64-bit; a bounded dense ID mapping has not been established. |
| Hash table | Average lookup can be efficient with a controlled load factor. | Collision handling, tombstones, probe limits and worst-case latency must be designed. |
| CAM / parallel comparison | Can compare many entries concurrently. | Potentially high LUT/register cost and placement/routing pressure. |

A purely sequential linear search through 1,024 records at 100 MHz could require up to 1,024 cycles, or 10.24 microseconds, for one worst-case lookup. That corresponds to about 97,656 such lookups per second if one lookup monopolizes the datapath. This is below the SRD's 1-million-events/s initial target if every event requires one such serialized lookup. A parallel search or indexed structure should therefore be evaluated.

### 9.2 Hash-table candidate

An open-addressing hash table is a candidate for mapping the 64-bit Order Reference Number to an order slot. A table with `2N` entries gives a maximum active load factor of 0.5 when all `N` order slots are occupied, before accounting for tombstone accumulation.

The implementation must define:

- Hash function and key mixing.
- Probe sequence.
- Maximum probes allowed per operation.
- Empty, occupied and tombstone states.
- Deletion behaviour.
- How tombstones are reclaimed or the table is rebuilt.
- Behaviour when no valid slot is found within the probe limit.
- Timing and throughput under adversarial/collision-heavy test patterns.

The 2N sizing is an estimate for exploration, not a final selection. Average-case performance alone is insufficient; bounded and measured worst-case behaviour is required.

### 9.3 Price-level lookup and ordering alternatives

Finding a price level and maintaining price priority are separate operations. A `(side, price)` index can find an existing level, but a newly created level must still be inserted into the correct sorted position.

| Approach | Potential benefit | Main trade-off |
|---|---|---|
| Sorted linked list | Simple representation; best level at head. | Finding insertion position may require scanning levels. |
| Sorted array | Binary-search lookup is possible. | Insertions/deletions may require shifting entries. |
| Balanced tree | Maintains sorted order with bounded tree depth when correctly balanced. | More complex rotations, pointer updates and verification. |
| Price-indexed buckets | Potentially direct lookup for a bounded price grid. | Requires known price range and tick-size mapping; not yet specified. |

**Open decision:** Select the price-level lookup and sorted-order mechanism after evaluating the expected number of distinct price levels, event mix, update rate, timing budget and implementation complexity.

## 10. Event Ordering and Processing Architecture

### 10.1 Initial sequential baseline

The first functional implementation should apply one normalized event at a time in feed order. The controller may use multiple internal clock cycles to complete an event, but it must not commit a later event before an earlier event whose state it depends on.

A conceptual controller sequence is:

```text
IDLE
  |
  v
ACCEPT_EVENT
  |
  v
VALIDATE_EVENT
  |
  v
LOOKUP_REQUIRED_RECORDS
  |
  v
CHECK_CAPACITY_AND_PRECONDITIONS
  |
  v
APPLY_STATE_UPDATE
  |
  v
UPDATE_AGGREGATES_AND_INDEXES
  |
  v
UPDATE_STATUS / REPORT COMPLETION
  |
  v
IDLE / ACCEPT NEXT EVENT
```

This is a conceptual flow, not a finalized FSM encoding.

### 10.2 Throughput budget

The SRD specifies an initial throughput target of 1 million events/s and a stretch target of 10 million events/s. At 100 MHz, the nominal clock-cycle budget per event is:

| Event rate | Clock | Nominal cycles per event |
|---:|---:|---:|
| 1 million events/s | 100 MHz | 100 cycles |
| 10 million events/s | 100 MHz | 10 cycles |
| 10 million events/s | 200 MHz | 20 cycles |

This is a system-level average budget, not proof that every event operation must have exactly that latency. The implementation must account for event mix, hash probes, price-level insertion, BRAM port conflicts, buffering and stalls. The actual sustainable rate must be measured.

### 10.3 Future pipelining and parallelism

Pipelining and parallel processing are future optimization opportunities, not initial correctness assumptions. Events that touch the same order or price level can have dependencies. Any later parallel architecture must preserve the required state-update order and ensure that later events observe earlier committed or correctly forwarded updates.

## 11. Error Handling and Validity

The order-book engine must not silently ignore an event that would change displayed book state.

| Condition | Required handling |
|---|---|
| ADD uses an already active order ID | Reject; preserve existing book state; record error. |
| CANCEL, DELETE or EXECUTE references unknown order | Reject; record error; do not partially update state. |
| Quantity exceeds remaining order quantity | Reject according to the event validation policy; preserve state. |
| New order arrives when order capacity is full | Reject or enter the defined capacity/recovery error state; do not overwrite an active order. |
| No price-level slot is available | Reject or enter the defined capacity/recovery error state; do not corrupt existing levels. |
| Hash lookup exceeds configured probe limit | Report lookup failure; do not guess an order or overwrite an entry. |
| Index or linked-list consistency check fails | Set order-book validity false and expose an internal consistency error. |
| Input FIFO cannot accept an event | Apply backpressure where supported; detect/report overflow if upstream cannot be stopped. |
| Feed sequence gap | ARM stops ordered forwarding/recovery; FPGA must not be presented with later events as if the stream were contiguous. |
| Reset during processing | Coordinate with DMA and event source; initialize state and mark book invalid until reloaded/replayed. |

The precise policy for continuing after an invalid but correctly sequenced event must be defined by the system recovery policy. The design must never report the book as valid if a state-changing event may have been lost or partially applied.

### 11.1 Suggested order-book status

The host-visible interface should provide at least:

- `BOOK_VALID`: displayed order-book state is trusted.
- `BOOK_READY`: order-book initialization has completed and the engine can accept events.
- `BOOK_ERROR`: an order-book processing or internal consistency error is present.
- `CAPACITY_ERROR`: the configured order or price-level capacity was exhausted.
- `ACTIVE_ORDER_COUNT`: current active order count.

Exact register addresses, bit positions, sticky/clear behaviour and interrupt behaviour belong in `arm_fpga_interface.md` and the hardware architecture document.

## 12. Verification Plan for the Order-Book Engine

The Python reference model and RTL must use the same explicitly documented event semantics. The FPGA results should be compared against the reference model after deterministic and randomized event sequences.

### 12.1 Functional tests

- ADD one BUY order.
- ADD one SELL order.
- ADD multiple orders at the same price.
- ADD orders at different prices and verify price ordering.
- Reject duplicate active order ID.
- Reject zero or invalid quantity where prohibited.
- Partial CANCEL and full-quantity CANCEL.
- EXECUTE partial quantity and execute the remaining quantity.
- EXECUTE_WITH_PRICE with Printable=`Y` and `N`, checking that book effects are identical while trade-statistics treatment differs.
- DELETE an order with a non-zero remaining quantity.
- REPLACE an order with the same price and with a different price.
- Verify inherited side and new order reference on REPLACE.
- Verify that TRADE and TRADE_REVERSAL do not change displayed order state.
- Remove the final order at a price level and verify that the level is removed.
- Empty the BUY side and SELL side independently and verify best-price validity.

### 12.2 Data-structure tests

- Hash collision between different order IDs.
- Hash collision between different `(side, price)` keys.
- Tombstone handling after repeated add/delete operations.
- Hash table at maximum supported load.
- Maximum active order capacity.
- Maximum number of distinct price levels.
- Free-slot allocation and release.
- Head, tail and middle removal from an order queue.
- Head, tail and middle insertion/removal in a sorted price-level structure.
- Linked-list consistency after long randomized sequences.
- Aggregate quantity underflow/overflow protection.

### 12.3 Invariant checks

Whenever `BOOK_VALID` is asserted, verification should check:

1. Every active order ID is unique.
2. Every active order has a non-zero remaining quantity.
3. Every active order belongs to exactly one active price level.
4. The order's stored side and price agree with its price-level record.
5. The sum of order remaining quantities at a price level equals that level's aggregate quantity.
6. The head and tail pointers correctly delimit each per-price-level order queue.
7. Each order queue preserves the required time priority.
8. BUY price levels are ordered from highest to lowest.
9. SELL price levels are ordered from lowest to highest.
10. Best bid and best ask correspond to the first active level on their respective sides.
11. Active-order count equals the number of active order slots.
12. No freed slot remains reachable from a lookup index or active list.
13. A rejected event leaves the prior book state unchanged.

### 12.4 Performance and implementation tests

- Measure event-processing cycles by event type.
- Measure average and worst observed lookup probes.
- Measure price-level insertion/removal cycles.
- Measure sustained event throughput under realistic event mixes.
- Test at 1,024 and 4,096 active-order capacities where supported.
- Record BRAM, LUT, FF and DSP utilization.
- Verify timing closure at the target clock.
- Measure FIFO occupancy and backpressure under burst traffic.

## 13. Open Design Decisions

| ID | Decision | Why it matters | Proposed resolution |
|---|---|---|---|
| OBD-01 | Final order-record bit layout | Determines storage width and BRAM packing | Finalize after reviewing required fields and link metadata. |
| OBD-02 | Order-ID lookup structure | Determines update latency and resource use | Benchmark linear, hash-based and parallel-compare candidates. |
| OBD-03 | Hash function and collision policy | Determines worst-case lookup behaviour | Define bounded probing, tombstone handling and stress tests. |
| OBD-04 | Price-level lookup structure | Determines price-level access latency | Compare hash indexing and alternative structures. |
| OBD-05 | Sorted price-level organization | Determines best-price access and insertion cost | Compare linked list, sorted array and balanced structure. |
| OBD-06 | Per-price time-priority structure | Determines ordering and order-removal complexity | Evaluate linked FIFO queues and exact ITCH priority rules. |
| OBD-07 | REPLACE priority treatment | Determines queue placement of replacement orders | Confirm against the official selected-feed specification. |
| OBD-08 | BRAM mapping and port organization | Logical bit count does not equal physical BRAM use | Synthesize candidate memories and inspect RAM inference. |
| OBD-09 | Aggregate quantity overflow policy | Determines field widths and error handling | Use derived safe width or a justified tighter maximum. |
| OBD-10 | Capacity-exhaustion behaviour | Prevents silent event loss and book corruption | Define host status and recovery procedure. |
| OBD-11 | Pipeline acceptance/commit protocol | Maintains event order and completion visibility | Specify with the ARM–FPGA interface. |
| OBD-12 | Depth window and analytics coupling | Defines market-depth output | Resolve in analytics/interface design. |

## 14. Initial Design Recommendation

For the first implementation, investigate the following architecture:

1. Fixed-capacity order slots stored in BRAM.
2. Fixed-capacity price-level slots stored in BRAM.
3. An order-ID lookup index mapping 64-bit order references to order slots.
4. A price-level lookup index mapping `(side, price)` to price-level slots.
5. Separate sorted BUY and SELL price-level structures.
6. FIFO order queues within each price level to preserve time priority.
7. A sequential event controller that applies normalized events in feed order.
8. Separate trade-statistics state and ARM Match Number ledger handling.

This is a **candidate baseline**, not a finalized design. The order lookup, price lookup, sorted price-level mechanism and BRAM mapping must be verified through RTL simulation, synthesis, timing analysis and performance measurement.

Do not add a DDR3-backed order book with a BRAM cache by default. The initial order capacity is bounded, so first evaluate whether the complete order-book state and lookup structures can reside efficiently in BRAM. DDR3 remains relevant to ARM-side feed state, the Match Number ledger, DMA buffers, snapshot/recovery data and future larger workloads.

## 15. Related Documents

| Document | Relationship |
|---|---|
| `system_requirements.md` | Defines initial and stretch order capacity, order-book behaviour, analytics and integrity requirements. |
| `market_data_protocol.md` | Defines ITCH message semantics and normalized event fields/mapping. |
| `hardware_architecture.md` | Defines PS/PL partition, memory and AXI architecture. |
| `arm_fpga_interface.md` | Will define event transfer, status, completion and trade-contribution reporting. |
| `data_flow.md` | Will describe event and result movement through the system. |
| `verification_plan.md` | Will define system-level and module-level verification. |

---

**Document status:** Version 0.1 — Initial order-book design draft.  
**Next recommended activity:** Finalize the logical order record and price-level record fields, then compare order-ID lookup alternatives before implementing the RTL.
