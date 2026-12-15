# Order Book Design

**Project:** FPGA-Accelerated Real-Time Financial Market-Data Processing Engine
**Document:** `order_book_design.md`
**Version:** 0.7

**Status:** Initial Detailed Design — Architecture Decisions Selected; RTL Verification Pending
**Target Hardware:** Digilent Arty Z7-20, Zynq-7020 (`XC7Z020-1CLG400C`)
**RTL Language:** SystemVerilog


**Aligned documents:** `system_requirements.md` v0.11; `market_data_protocol.md` v1.3; `hardware_architecture.md` v0.10; `data_flow.md` v0.7; `software_architecture.md` v0.6; `arm_fpga_interface.md` v0.5

**Date:** 15 December 2026

**Maintenance note:** Version 0.7 states pool conservation with RESERVED records in flight and clarifies that EXECUTE uses stored display price only for internal price-level updates; it does not produce execution-price output. Version 0.6 reconciles pre-mutation rejection and fail-stop validity wording and corrects cross-document references. Version 0.5 aligned the event semantics with the six-operation book-only contract. The fixed 465-bit / 59-byte ABI is unchanged; execution price, Match Number and event flags are reserved-zero in the book-only profile.

---

## Document Status and Conventions

### Revision 0.7 changes

- Clarified FREE + RESERVED + ACTIVE conservation during in-flight operations and FREE + ACTIVE at quiescence.
- Clarified that EXECUTE uses the stored display price only to update the corresponding level.
- Updated current references and record-layout wording.

### Revision 0.6 changes

- Reconciled deterministic pre-mutation semantic rejection with fail-stop capacity/internal/memory faults; confirmed `BOOK_VALID` is preserved for pre-mutation semantic rejection and cleared for faults that can compromise reconstructed state.
- Aligned current cross-document references with the six-operation book-only contract and AXI4-Lite progress/status snapshot interface.

### Revision 0.5 changes

- Froze the six-operation event profile and made trade-statistics, Match Number ledger and reversal functionality explicitly out of scope.

### Revision 0.4 changes

- Linked the detailed PL unit, event, pipeline, forwarding and AXI-memory checks to `verification_plan.md` v0.3; retained this document as the authority for detailed internal invariants and update algorithms.

### Revision 0.3 changes

- Linked the proposed software-visible progress/snapshot ABI to `arm_fpga_interface.md` v0.1; retained event-tag generation and RTL rollover verification as implementation obligations.

### Revision 0.2 changes

- Aligned document references with SRD v0.4, protocol v0.7 and hardware architecture v0.4.
- Added `data_flow.md` v0.1 as the authority for cross-component event lifecycle, operating modes, reset/shutdown and monitoring flow.
- Clarified that progress watermark identity is scoped by the internal stream-session ID and associated with event-tag and source feed-sequence context; feed-sequence gaps caused by instrument filtering do not define FPGA event order.
- Reaffirmed that watermark semantics, event publication and retirement remain owned by this design and the protocol contract, while software-visible register and coherent snapshot encoding is owned by the ARM–FPGA interface document.

This document specifies the internal FPGA design of the displayed order-book engine. It records selected design directions and provisional implementation parameters. It does not claim that the RTL has already been implemented, synthesized, timing-closed or measured.

The following labels are used:

- **Agreed design decision** — selected project direction.
- **Provisional parameter** — an initial value to be validated by simulation, synthesis or measurement.
- **Implementation requirement** — behaviour the RTL must preserve.
- **Open implementation item** — detail that still needs to be resolved before RTL integration is frozen.

The external market-data event semantics and normalized payload are owned by `market_data_protocol.md`. This document defines how the FPGA represents and applies those events.

The end-to-end flow across the PC, ARM, DMA, FPGA, memory and host is
defined in `data_flow.md`; the ARM-side software modules and buffer/control
ownership are defined in `software_architecture.md`. This order-book document remains authoritative
for internal PL record structures, lookup structures, reservation,
forwarding, event publication/retirement and structural invariants.

## Diagram references

The detailed PL unit/event/pipeline/AXI-memory verification sections below are coordinated with the cross-layer [Verification Plan](../verification/verification_plan.md) v0.21. This document remains authoritative for the internal invariants and event algorithms.

See [order-book data structures](../../diagrams/05_orderbook_structures.svg) and [event processing pipeline](../../diagrams/06_event_pipeline.svg). These diagrams summarize the selected logical organization; they do not replace the record layouts, pointer rules or event algorithms specified below.

---

# 1. Purpose and Scope

## 1.1 Purpose

This document defines the internal design of the FPGA-based displayed order-book engine.

It specifies:

- Individual order and price-level records.
- Order-ID and price-level lookup structures.
- FIFO time-priority queues and sorted price-level lists.
- Record allocation and release.
- DDR3 and BRAM placement.
- Event processing and state transitions.
- Multi-event pipeline ordering, publication and retirement.
- Forwarding buffers and hazard handling.
- AXI memory transaction rules.
- Initialization, backpressure, failure handling and verification.

## 1.2 Initial Scope

The initial design supports one selected financial instrument and one logical displayed order book.

The book maintains separate BUY and SELL sides. It stores individual active orders and preserves feed-defined time priority within each price level.

Initial capacity:

| Resource | Initial capacity | Status |
|---|---:|---|
| Active order records | 1,024 | Selected |
| Active price-level records | 1,024 | Selected |
| Order-ID hash buckets | 2,048 | Selected |
| Price-level hash buckets | 2,048 | Selected |
| Order-record forwarding entries | 16 | Provisional |
| Price-level forwarding entries | 16 | Provisional |
| Order-bucket forwarding entries | 16 | Provisional |
| Price-bucket forwarding entries | 16 | Provisional |
| In-flight event-tracking entries | 16 | Provisional |
| Outstanding DDR reads | 4 | Provisional limit |
| Outstanding DDR writes | 4 | Provisional limit |

A 4,096-active-order stretch target is retained for later evaluation. It requires a capacity review of the record pools, pointer encoding, bucket counts, buffer sizing and BRAM usage. It is not achieved by changing only a configuration register.

## 1.3 Design Boundary

The FPGA receives normalized events from the ARM Processing System (PS). The ARM is responsible for:

- UDP reception.
- MoldUDP64 framing, session and feed-wide sequence processing.
- ITCH parsing and message-length validation.
- Instrument filtering and normalized-event construction.
- Feed recovery coordination.

The FPGA is responsible for:

- Normalized-event acceptance and validation.
- Displayed order-book reconstruction.
- Best bid, best ask, spread and selected book analytics.
- Book-validity reporting.
- Ordered processing progress and event-error reporting.

The design is a **market-data consumer**. It does not accept customer orders, perform exchange-side matching or execute trades.

## 1.4 Initial Event Scope

The normalized interface and reference model support exactly six
book-changing operations:

| Event | Displayed-book action |
|---|---|
| `ADD` | Create an order |
| `CANCEL` | Reduce remaining quantity |
| `DELETE` | Remove all remaining quantity |
| `EXECUTE` | Reduce remaining quantity |
| `EXECUTE_WITH_PRICE` | Reduce remaining quantity |
| `REPLACE` | Replace old order ID with new order ID |

Normalized codes `0x07`, `0x08` and all other unsupported values are
rejected. The normalized payload retains its 465-bit / 59-byte layout,
but `execution_price`, `match_number` and `event_flags` are reserved-zero
fields. No trade-statistics or broken-trade processing is part of this
project.

# 2. Interface and Event Representation

This section records the event-frame and numeric representation assumptions used by the internal book design. The wire-level authority remains `market_data_protocol.md` v1.3.

## 2.1 Normalized Event Interface

The interface is defined by `market_data_protocol.md` v1.3:

- 465-bit logical event payload.
- 59-byte canonical MSB-first serialized event image.
- Seven zero padding bits after the 465 logical bits.
- 256-bit AXI4-Stream `TDATA`.
- Two beats per event.
- Beat 0: 32 valid bytes, `TKEEP=0xFFFFFFFF`, `TLAST=0`.
- Beat 1: 27 valid bytes, `TKEEP=0x07FFFFFF`, `TLAST=1`.
- Byte lane 0 is `TDATA[7:0]`; the first serialized byte is placed in that lane.
- AXI4-Stream transfer acceptance occurs only when `TVALID && TREADY`.

The FPGA must validate the complete event frame and its field-validity rules before allowing it to mutate the book.

## 2.2 Quantity Widths

**Agreed design decision:** Use 64-bit unsigned internal quantities for:

- `REMAINING_QTY` in each order record.
- `TOTAL_QTY` in each price-level record.
- Related aggregate arithmetic and overflow/underflow checks.

The normalized event's `Quantity` field remains 32 bits as specified by `market_data_protocol.md` v1.3. The FPGA zero-extends that field to 64 bits before storing or using it in internal arithmetic.

This does not change the ARM–FPGA event payload or serialized interface.

All aggregate additions must detect 64-bit overflow. All subtractions must detect underflow. A detected arithmetic inconsistency is a book-state fault and clears `BOOK_VALID`. Deterministic pre-mutation semantic rejections preserve the existing snapshot and validity; capacity exhaustion and internal consistency/memory faults use the fail-stop path.

## 2.3 Price and Identifier Representation

- Order reference number: unsigned 64-bit.
- Display price: unsigned 32-bit integer using the protocol-defined Price (4) scale.
- Side: one bit; `0=BUY`, `1=SELL`.
- Record indices and record pointers: 11 bits.
- NULL pointer: value 1,024.
- Valid record indices: 0 through 1,023.
- Pointer values 1,025 through 2,047 are reserved/invalid and must not be dereferenced.

## 2.4 Event Ordering Requirements

The ARM supplies selected-instrument events in feed order. The FPGA may overlap internal lookup and preparation work for multiple events, but it must preserve ordered logical state.

The required ordering properties are:

1. Event acceptance follows the input stream order.
2. A younger event cannot consume a partially published update from an older event.
3. Complete logical event updates are published in acceptance order.
4. Events retire in acceptance order.
5. Independent DDR responses may arrive at different times, but memory visibility and event completion must remain correct.
6. The FPGA must not use carried feed-sequence gaps between selected-instrument events as evidence of feed loss. Feed-wide sequencing belongs to the ARM.

---

# 3. High-Level Data Organization

The order book uses two complementary lookup structures:

1. An **order-ID hash table** maps a 64-bit order reference number to an order-record index.
2. A **price-level hash table** maps `(SIDE, PRICE)` to a price-level-record index.

Each active order also belongs to exactly one price-level FIFO queue. Each active price level belongs to exactly one sorted list for its side.

```text
                       NORMALIZED EVENT
                              |
                              v
                      ORDER EVENT DISPATCH
                              |
              +---------------+----------------+
              |                                |
              v                                v
       ORDER-ID HASH TABLE              PRICE-LEVEL HASH TABLE
       (BRAM bucket heads)              (BRAM bucket heads)
              |                                |
              v                                v
       ORDER RECORD POOL                PRICE-LEVEL RECORD POOL
            (DDR3)                            (DDR3)
              |                                |
              v                                v
       Per-price FIFO queue  <-------->  Aggregate quantity/count
              |                                |
              |                                v
              |                       Sorted BUY / SELL lists
              |                                |
              +---------------+----------------+
                              |
                              v
                 BEST BID / BEST ASK / DEPTH
```

The diagram is logical. The actual implementation uses forwarding buffers and event-level publication tracking around accesses to these structures.

---

# 4. Order Record Design

## 4.1 Purpose

An order record represents one active displayed order. It must contain the data required to locate, reduce, delete and replace that order without depending on a separate software data structure.

Each order record contains:

- 64-bit order reference number.
- Display price and side.
- 64-bit remaining quantity.
- Price-level reference.
- Doubly linked FIFO pointers.
- Doubly linked order-hash chain pointers.
- Free-list pointer.
- Record state.

`PRICE` and `SIDE` are intentionally retained in the order record even though the referenced price-level record also contains them. This lets an execution identify the corresponding price level directly from the order record; it does not create or report an execution price. The duplicated values also provide an invariant check against the referenced price level.

## 4.2 Fixed Record Size

**Agreed design direction:** 32 bytes (256 bits) per order record.

The logical packed-record bit layout below uses bit zero as the least-significant bit of the 256-bit record.

| Field | Width | Bit range | Meaning |
|---|---:|---:|---|
| `ORDER_ID` | 64 | `[63:0]` | ITCH Order Reference Number |
| `PRICE` | 32 | `[95:64]` | Display price integer |
| `REMAINING_QTY` | 64 | `[159:96]` | Remaining displayed quantity |
| `SIDE` | 1 | `[160]` | 0=BUY, 1=SELL |
| `PRICE_LEVEL_REF` | 11 | `[171:161]` | Referenced price-level record |
| `QUEUE_PREV` | 11 | `[182:172]` | Previous order in price-level FIFO |
| `QUEUE_NEXT` | 11 | `[193:183]` | Next order in price-level FIFO |
| `HASH_PREV` | 11 | `[204:194]` | Previous order in order-ID hash chain |
| `HASH_NEXT` | 11 | `[215:205]` | Next order in order-ID hash chain |
| `FREE_NEXT` | 11 | `[226:216]` | Next order in free list |
| `STATE` | 2 | `[228:227]` | Record state |
| `RESERVED` | 27 | `[255:229]` | Reserved; write as zero in record-layout revision 0.1 |

The defined fields use 229 bits. Twenty-seven bits remain reserved within the fixed 256-bit record.

### Record state encoding

| Encoding | State | Meaning |
|---|---|---|
| `2'b00` | `FREE` | Record belongs to the order free list |
| `2'b01` | `RESERVED` | Record reserved by an in-flight event but not yet published active |
| `2'b10` | `ACTIVE` | Record represents an active displayed order |
| `2'b11` | Invalid | Reserved; detection should raise an internal state error |

`FREE_NEXT` is meaningful only while the record is `FREE`. Queue and hash pointers are meaningful only for the corresponding active structure.

## 4.3 Record Address Calculation

The order-record pool is a contiguous DDR3 region with a 32-byte-aligned base address.

\[
A_{order}(i)=ORDER\_POOL\_BASE + (i \times 32)
\]

The record index `i` must be in the range 0–1,023.

The record layout is transferred through the 64-bit AXI memory interface as four 64-bit beats. The precise AXI lane mapping and SystemVerilog packed-vector slicing must be implemented consistently and verified with memory test patterns.

---

# 5. Price-Level Record Design

## 5.1 Purpose

A price-level record represents one active `(SIDE, PRICE)` combination. It aggregates all active orders at that side and price and anchors the time-priority FIFO.

Each active level contains:

- Side and price.
- Aggregate remaining quantity.
- Number of active orders.
- FIFO head and tail.
- Price-level hash-chain links.
- Sorted-list previous and next links.
- Free-list pointer.
- Record state.

## 5.2 Fixed Record Size

**Agreed design direction:** 32 bytes (256 bits) per price-level record.

| Field | Width | Bit range | Meaning |
|---|---:|---:|---|
| `PRICE` | 32 | `[31:0]` | Price represented by level |
| `SIDE` | 1 | `[32]` | 0=BUY, 1=SELL |
| `TOTAL_QTY` | 64 | `[96:33]` | Aggregate remaining quantity |
| `ORDER_COUNT` | 11 | `[107:97]` | Number of orders at level |
| `QUEUE_HEAD` | 11 | `[118:108]` | Oldest order |
| `QUEUE_TAIL` | 11 | `[129:119]` | Newest order |
| `HASH_PREV` | 11 | `[140:130]` | Previous level in price hash chain |
| `HASH_NEXT` | 11 | `[151:141]` | Next level in price hash chain |
| `PRICE_PREV` | 11 | `[162:152]` | Previous level in sorted side list |
| `PRICE_NEXT` | 11 | `[173:163]` | Next level in sorted side list |
| `FREE_NEXT` | 11 | `[184:174]` | Next price level in free list |
| `STATE` | 2 | `[186:185]` | Record state |
| `RESERVED` | 69 | `[255:187]` | Reserved; write as zero in record-layout revision 0.1 |

The defined fields use 187 bits. Sixty-nine bits remain reserved.

The same state encodings apply as for order records: `FREE`, `RESERVED`, `ACTIVE`, with the fourth encoding invalid/reserved.

`ORDER_COUNT` is 11 bits so it can represent 0 through 1,024. A valid active price level must have at least one order; therefore, its count must be in the range 1 through 1,024.

## 5.3 Price-Level Address Calculation

The price-level pool is a contiguous DDR3 region with a 32-byte-aligned base address.

\[
A_{level}(i)=PRICE\_POOL\_BASE + (i \times 32)
\]

The valid record index is 0–1,023. One record is 32 bytes and uses four 64-bit AXI beats.

---

# 6. Memory Architecture

## 6.1 Selected Memory Placement

| Structure | Location | Capacity / size | Reason |
|---|---|---:|---|
| Order records | DDR3 | 1,024 × 32 bytes = 32 KiB | Full record pool placed in external memory from the first implementation |
| Price-level records | DDR3 | 1,024 × 32 bytes = 32 KiB | Same placement strategy as order records |
| Order-ID bucket table | BRAM | 2,048 × 11 bits | Small, local bucket-head lookup |
| Price-level bucket table | BRAM | 2,048 × 11 bits | Small, local bucket-head lookup |
| Global book metadata | PL registers/flip-flops | Small fixed set | Immediate control and list/free-list metadata |
| Event and forwarding buffers | BRAM/registers | Provisional depths | Local pipeline state and pending versions |


The two DDR record pools consume 64 KiB in total:

\[
1024 \times 32 + 1024 \times 32 = 65536\text{ bytes}
\]

Each bucket table contains 2,048 11-bit pointers:

\[
2 \times 2048 \times 11 = 45056\text{ bits}
\]

That is 5.5 KiB of logical bucket data, excluding BRAM primitive granularity and any implementation-specific banking/port overhead.

The chosen placement is intentional: both record pools use DDR3 from the beginning so the project does not need to migrate the record structures from BRAM to DDR when capacity or access patterns grow. This increases memory-access latency and makes forwarding, transaction tracking and access locality important.

## 6.2 DDR Access Path

The PL uses a dedicated AXI memory master through a Zynq PS High-Performance (HP) interface to access the order and price-level record pools.

**Selected direction:**

- AXI memory data width: 64 bits.
- Record stride: 32 bytes.
- One complete record: four 64-bit data beats.
- Record base addresses: aligned to 32 bytes.
- Burst-capable AXI master from the initial implementation.
- Maximum four outstanding reads.
- Maximum four outstanding writes.
- Read and write issuance may proceed independently.
- Read and write request arbitration is round-robin between order-record and price-level request sources.
- The actual HP port configuration, AXI address width, clocking and Vivado interconnect must be verified against the implemented block design.

No physical DDR address is hardcoded in this document. Base addresses are assigned by the system memory map and provided through configuration.

## 6.3 AXI Transaction Tracking

The AXI master must track every outstanding transaction. Each transaction context includes at least:

- AXI transaction ID.
- Event tag.
- Record type (order or price level).
- Record index.
- Read/write purpose.
- Beat progress.
- Completion and error status.

The read side and write side have independent outstanding-transaction limits of four. A request is not considered complete until its associated response has been received and checked.

The use of multiple AXI IDs means response arrival may not match request issue order. Responses must be routed to the correct event and record context.

## 6.4 Same-Record Ordering

Different records may be written concurrently. Writes to the same record must preserve event order.

Example:

```text
E1 updates Order 1001: Qty = 500
E2 updates Order 1001: Qty = 400
```

The older E1 write must not be allowed to overwrite the newer E2 state after E2 has become the current DDR version.

Implementation requirements:

1. A newer write to a record must not become effective in DDR before an older write to that same record.
2. A later write to the same record waits until older writes to that record have completed successfully, unless the memory scheduler can prove an equivalent ordering guarantee.
3. Writes to unrelated record indices may proceed concurrently.
4. Forwarding entries are retained until their write succeeds and no unresolved younger dependency still requires that version.
5. Any unsuccessful write response affecting book state is a fatal memory error under the initial recovery policy.

## 6.5 BRAM Bucket Tables

The order-ID and price-level bucket tables contain 2,048 entries each. Every bucket entry stores an 11-bit record pointer.

- Bucket indices range from 0 through 2,047.
- Bucket pointer values 0 through 1,023 identify records.
- Pointer value 1,024 means NULL.
- Pointer values 1,025 through 2,047 are invalid when used as record pointers.

The bucket tables are initialized to NULL. Bucket-head changes are covered by dedicated forwarding buffers so a younger event cannot read a stale BRAM bucket head while an older event has a published pending update.

The physical BRAM port arrangement and banking must be selected in RTL/Vivado. The logical capacity is fixed at 2,048 entries per table.

## 6.6 BRAM Cache

A BRAM cache for order or price-level records is **not part of the initial baseline**. It may be evaluated later if measured DDR access behaviour demonstrates useful locality and a meaningful performance benefit.

A cache would require a separate tag, replacement, write policy and consistency design. It must not be added merely because DDR has higher latency.

---

# 7. Order-ID Hash Table

## 7.1 Organization

The order-ID hash table maps a 64-bit `ORDER_ID` to an order-record index.

- Bucket count: 2,048.
- Bucket pointer width: 11 bits.
- Collision resolution: separate chaining.
- Chain traversal: sequential.
- Order-record chain links: `HASH_PREV` and `HASH_NEXT`.
- Provisional maximum load factor at 1,024 active orders: 0.5.

A load factor of 0.5 does not guarantee a maximum chain length. The selected hash function must be measured with realistic and adversarial identifiers.

## 7.2 Hash Function

The selected initial hash is XOR folding of the 64-bit order identifier into 11 bits:

```text
H_order(ID) =
    ID[10:0]
  XOR ID[21:11]
  XOR ID[32:22]
  XOR ID[43:33]
  XOR ID[54:44]
  XOR {2'b00, ID[63:55]}
```

The final term `{2'b00, ID[63:55]}` is zero-extended to 11 bits. The result is an 11-bit bucket index in the range 0–2,047.

This is a simple hardware-friendly starting point. It is not assumed to be uniformly distributed. Chain lengths and lookup latency must be measured with captured or generated order IDs, including collision-heavy tests.

## 7.3 Lookup Behaviour

The lookup engine traverses a bucket's separate chain sequentially:

1. Compute the bucket index from the requested order ID.
2. Check the order-bucket forwarding buffer for the newest applicable published bucket-head version.
3. If no applicable pending bucket update exists, use the BRAM bucket head.
4. Read the pointed-to order record, using the order-record forwarding buffer before issuing a DDR read.
5. Compare `ORDER_ID`.
6. If it does not match, follow `HASH_NEXT`, again checking forwarding before DDR.
7. Stop on a match or NULL.
8. Range-check every pointer before dereference.

A hash lookup has average-case benefits only when the hash distribution is suitable. Separate chaining and sequential traversal have worst-case latency proportional to chain length.

**Selected concurrency rule:** one outstanding order-ID lookup per order lookup engine. This does not mean only one event may be in the entire pipeline; multiple events may occupy different stages, but order lookup requests are serialized through this lookup engine in the initial implementation.

---

# 8. Price-Level Hash Table

## 8.1 Organization

The price-level hash table maps the combined key `(SIDE, PRICE)` to a price-level-record index.

- Bucket count: 2,048.
- Bucket pointer width: 11 bits.
- Collision resolution: separate chaining.
- Chain traversal: sequential.
- Price-level chain links: `HASH_PREV` and `HASH_NEXT`.
- Provisional maximum load factor at 1,024 active levels: 0.5.

## 8.2 Key and Hash Function

Construct a 33-bit key:

```text
K[32]    = SIDE
K[31:0]  = PRICE
```

The selected initial hash combines three 11-bit chunks:

\[
H_{level}(K)=K[10:0]\oplus K[21:11]\oplus K[32:22]
\]

The result is a bucket index from 0 through 2,047.

As with the order-ID hash, the XOR function is a hardware-friendly starting point, not a claim of uniform distribution. Test it with realistic instrument price patterns and adversarial inputs.

## 8.3 Lookup Behaviour

The price-level lookup follows the same high-level rules as order lookup:

1. Construct the key from side and price.
2. Search the price-bucket forwarding buffer for the newest applicable published bucket-head version.
3. If no applicable version exists, use the BRAM bucket head.
4. Read each candidate price-level record through the price-level forwarding buffer before DDR.
5. Compare both `SIDE` and `PRICE`.
6. Follow `HASH_NEXT` until a match or NULL is found.
7. Range-check each pointer.

**Selected concurrency rule:** one outstanding price-level lookup per price-level lookup engine. This can operate independently of the one outstanding order-ID lookup, subject to shared DDR arbitration and event dependencies.

---

# 9. Price-Level Ordering

## 9.1 Selected Representation

Maintain two sorted doubly linked lists of active price-level records:

- BUY list: descending price order.
- SELL list: ascending price order.

Global metadata stores:

- `BUY_HEAD`
- `BUY_TAIL`
- `SELL_HEAD`
- `SELL_TAIL`

The head is always the best price on that side:

- `BUY_HEAD` is the highest active BUY price (best bid).
- `SELL_HEAD` is the lowest active SELL price (best ask).

Both head and tail pointers are maintained.

## 9.2 New Price-Level Insertion

A new price level is inserted by scanning from the appropriate list head.

For BUY:
- Traverse while the current price is greater than the new price.
- Insert before the first lower-priced level.
- If no such level is found, insert at the tail.

For SELL:
- Traverse while the current price is lower than the new price.
- Insert before the first higher-priced level.
- If no such level is found, insert at the tail.

The insertion must update both neighbour links and the appropriate list head/tail metadata.

The operation is O(n) in the number of active price levels in the worst case. It is not treated as constant-time merely because link updates are constant-time after the insertion point has been found.

## 9.3 Removal

When a price level becomes empty:

1. Unlink it from its sorted side list.
2. Update its previous and next neighbour records.
3. Update the appropriate side head/tail if necessary.
4. Remove it from the price-level hash chain.
5. Mark it free and return it to the price-level free list when reuse is safe.

---

# 10. Per-Price Time-Priority FIFO

## 10.1 Selected Representation

Each price level maintains a doubly linked FIFO queue of order-record indices.

The price-level record contains:
- `QUEUE_HEAD`: oldest active order at this price.
- `QUEUE_TAIL`: newest active order at this price.

Each order record contains:
- `QUEUE_PREV`.
- `QUEUE_NEXT`.

## 10.2 ADD

A valid new order is appended to the queue tail. This preserves the feed-defined time order for orders at the same price.

## 10.3 Removal

For a full execution, full cancellation or delete:

- Update the previous order's `QUEUE_NEXT`.
- Update the next order's `QUEUE_PREV`.
- Update the price-level head/tail if the removed order was an endpoint.
- Decrement `ORDER_COUNT`.
- Subtract the removed remaining quantity from `TOTAL_QTY`.

Partial cancellation or execution changes the remaining quantity and aggregate but does not change queue position.

## 10.4 Invariants

- `QUEUE_HEAD` is NULL if and only if the queue is empty.
- `QUEUE_TAIL` is NULL if and only if the queue is empty.
- An active level has a non-empty queue.
- Head has `QUEUE_PREV=NULL`.
- Tail has `QUEUE_NEXT=NULL`.
- Every queued order points back to the containing price level.
- Previous/next links are mutually consistent.
- `ORDER_COUNT` equals the number of records in the queue.
- `TOTAL_QTY` equals the sum of `REMAINING_QTY` for the queue.

---

# 11. Record Allocation and Global Metadata

## 11.1 Separate Free Lists

Use independent free lists for order records and price-level records.

- Order records use `FREE_NEXT`; global register `ORDER_FREE_HEAD`.
- Price-level records use `FREE_NEXT`; global register `PRICE_LEVEL_FREE_HEAD`.

Initial construction:

```text
0 -> 1 -> 2 -> 3 -> ... -> 1023 -> NULL
```

The free-list head is NULL when no free records remain.

## 11.2 Allocation

An event must reserve the necessary record and forwarding resources before it starts state mutation.

The reservation controller operates in event acceptance order. It prevents two in-flight events from claiming the same record or buffer slot.

For an allocation:
1. Check that a free record is available.
2. Reserve the current free-list head.
3. Advance the reservation-side free-list pointer.
4. Mark the record `RESERVED`.
5. Associate the reservation with the event tag.
6. Publish the record as `ACTIVE` only when the complete event update is published.

The exact register/journal implementation for reservation-side allocator metadata must be made explicit in RTL. Reservation state is not yet published book state.

## 11.3 Release

A record is not reusable while an older DDR write to its slot remains outstanding or while a required dependency still needs its current version.

Once the record has been removed from the logical book, outstanding writes have been resolved successfully and reuse is safe:
1. Mark the record `FREE`.
2. Set its `FREE_NEXT` to the current free-list head.
3. Update the free-list head to this record index.

## 11.4 Global Metadata

The following state is maintained in PL registers/flip-flops:

- Order free-list head.
- Price-level free-list head.
- BUY head and tail.
- SELL head and tail.
- Active order count.
- Active price-level count.
- Book validity and initialization status.
- Event progress watermarks and error context.

Global metadata updates are part of the event's logical state transition. They must not become visible to a younger dependent event before the event-level publication point.

The RTL must provide an event-tagged pending metadata mechanism or an equivalent ordered reservation/publication implementation. A younger event must use the newest applicable published metadata version. The chosen implementation must be verified with consecutive events changing the same list endpoint, allocator head or active count.

---

# 12. Event State-Transition Procedures

All event procedures use the common framework:

1. Accept and assign an event tag.
2. Validate the normalized frame and event-specific fields.
3. Perform required read-only lookups.
4. Resolve dependencies against older in-flight events.
5. Reserve all required record, forwarding and metadata resources.
6. Prepare complete updated record images and bucket/metadata changes.
7. Publish the complete logical event update.
8. Write updates to DDR/BRAM as scheduled.
9. Retire in event acceptance order after required completion conditions.

No event may mutate published book state before all resources required for that event have been reserved.

## 12.1 ADD

Input fields:
- Order ID.
- Side.
- Display price.
- Added quantity.

Procedure:
1. Validate side, price and positive quantity according to the project event-validity rules.
2. Look up the order ID; reject a duplicate active ID.
3. Look up `(SIDE, PRICE)` in the price-level hash table.
4. Reserve one order record.
5. If the price level does not exist, reserve one price-level record and the required sorted-list/hash metadata resources.
6. Reserve all required order/price forwarding entries and bucket-head forwarding entries.
7. Prepare the new order record.
8. Append it to the target level's FIFO tail.
9. Increase the level's aggregate quantity and order count.
10. If the level is new, insert it into the price-level hash chain and sorted side list.
11. Insert the order into the order-ID hash chain.
12. Publish the complete logical update.

If the record pools are temporarily busy because of outstanding reservations or forwarding pressure, apply backpressure. A deterministic semantic rejection detected during read-only preflight (for example, duplicate active order ID, unknown referenced order, or quantity greater than the known remaining quantity) must not mutate the book and is reported as `REJECTED`; the reference-model policy leaves the prior snapshot and `BOOK_VALID` unchanged for this pre-mutation rejection. If configured active capacity is genuinely exhausted, or an internal pointer/list/aggregate/AXI-memory consistency fault means the reconstructed state can no longer be trusted, report a fault, clear `BOOK_VALID` and initiate recovery.

## 12.2 CANCEL

Input fields:
- Existing Order ID.
- Cancellation quantity.

Procedure:
1. Look up the order.
2. Validate that the cancellation quantity is non-zero and no greater than remaining quantity.
3. Resolve the referenced price level.
4. Reserve the required forwarding and metadata resources.
5. Subtract the cancellation quantity from `REMAINING_QTY` and `TOTAL_QTY`.
6. If remaining quantity is non-zero, preserve the order's FIFO position.
7. If remaining quantity becomes zero, unlink the order from its FIFO and order-ID hash chain and mark it for safe release.
8. If the price level becomes empty, remove it from its hash chain and sorted list and mark it for safe release.
9. Publish the complete logical update.

A cancellation reduces the displayed remaining quantity; it does not represent an execution event.

## 12.3 EXECUTE

Input fields:
- Existing Order ID.
- Executed quantity.
- Source feed sequence and stream-session metadata; execution-price/Match Number/event-flag fields are zero in the normalized book-only contract.

Procedure:
1. Look up the order.
2. Read its stored display price to locate the corresponding price-level record; no execution-price output is produced.
3. Validate that executed quantity is non-zero and no greater than remaining quantity.
4. Apply the same displayed-book quantity reduction and removal procedure as `CANCEL`.
5. Publish the book update.
6. Complete the order-book state update and report progress through the event-tracking mechanism.

`EXECUTE` does not carry an execution price in the normalized ingress contract. The FPGA uses the resting order’s stored display price only to locate and update the corresponding price-level aggregate; it does not calculate, emit or report an execution price.

## 12.4 EXECUTE_WITH_PRICE

Input fields:
- Existing Order ID.
- Executed quantity.
- Executed quantity only. Source execution price, Match Number and Printable metadata are validated by the ARM parser where required, then discarded before normalized-event construction.

Procedure:
1. Look up the order and its price level.
2. Validate executed quantity.
3. Apply the same displayed-book reduction as `EXECUTE`.
4. Publish the book update.
5. Complete the order-book quantity update; execution metadata is not part of the normalized book-only profile.

Source Printable metadata is validated by the ARM parser where present, but it is not forwarded to the FPGA and has no effect on displayed-book semantics.

## 12.5 DELETE

Input fields:
- Existing Order ID.
- Quantity field must be zero in the normalized contract.

Procedure:
1. Look up the order and its price level.
2. Read the complete remaining quantity from the order record.
3. Remove that quantity from the price-level aggregate.
4. Unlink the order from the FIFO and order-ID hash chain.
5. If the level becomes empty, remove it from the price-level hash chain and sorted list.
6. Publish the complete logical update.
7. Release the records only when DDR and dependency rules make reuse safe.

## 12.6 REPLACE

Input fields:
- Original Order ID.
- New Order ID.
- New price.
- New quantity.

The replacement inherits the original order's side. It receives a new order reference and new time priority.

Procedure:
1. Look up the original order.
2. Validate the new ID, price and quantity.
3. Check that the new ID is not already active.
4. Look up the new `(SIDE, PRICE)` level.
5. Determine whether the old level will become empty after removing the original order.
6. Reserve the necessary order/price forwarding entries, bucket updates and any new price-level resource.
7. Reuse the original order-record slot for the replacement where possible. This avoids requiring a second order slot when the active-order count is already at capacity.
8. Remove the old order ID from its original hash chain.
9. Remove the old order from its original FIFO and aggregate.
10. Remove the old price level if it becomes empty.
11. Create or locate the new price level.
12. Insert the replacement order at the tail of the new level's FIFO, including when the price is unchanged.
13. Insert the new order ID into its hash chain.
14. Publish all old-ID removal and new-ID insertion effects as one logical event.

If the old price level becomes empty and a new level must be created while the price-level pool is otherwise full, the allocator may reuse the old level record within the same event, but only if the complete transition is reserved and safely prepared before publication. This reuse path must be explicitly tested.

---

## 12.7 Unsupported normalized event codes

The order-book engine supports only codes `0x01` through `0x06` as defined
in `market_data_protocol.md` v1.3. Codes `0x07`, `0x08` and all other
unknown values are rejected before state mutation. Trade-statistics,
trade-reversal and trade-contribution reporting are outside this project's
scope and are not implemented.

# 13. Multi-Event Pipeline and Event Tracking

## 13.1 Multiple Events in Flight

**Agreed design decision:** Multiple events may be in flight at different pipeline stages.

This does not mean every structure accepts multiple concurrent lookup requests. The initial design has:
- One outstanding order-ID lookup per order lookup engine.
- One outstanding price-level lookup per price-level lookup engine.
- Up to four outstanding DDR reads overall, subject to those lookup-engine limits and other reads.
- Up to four outstanding DDR writes.

Events can overlap in validation, dependency waiting, resource reservation, update preparation, writeback and retirement where resources and dependencies permit.

## 13.2 Event-Tracking Queue

Use a central in-order event-tracking queue.

- Depth: 16 entries initially (provisional).
- Each accepted event receives a 32-bit internal event tag.
- The event tag is separate from the 64-bit feed sequence number.
- The 32-bit internal stream-session ID from the normalized event identifies the current ARM–FPGA stream epoch.
- A tag must not be reused while an older event with that tag remains in flight. Wrap handling must be defined so age comparisons remain unambiguous.

Each tracking entry holds at least:
- Internal event tag.
- Stream-session ID.
- Feed sequence number.
- Event type.
- Processing state.
- Publication state.
- Outstanding read count.
- Outstanding write count.
- Resource reservation state.
- Error status.

## 13.3 Progress Watermarks

Expose three ordered progress watermarks:

| Watermark | Meaning |
|---|---|
| `LAST_ACCEPTED` | Latest event accepted from the normalized stream |
| `LAST_PUBLISHED` | Latest contiguous event whose complete logical state update is visible to younger dependent events |
| `LAST_RETIRED` | Latest contiguous event whose required memory writes and internal completion conditions have succeeded |

Each watermark must be associated with the current stream-session ID and the corresponding event tag/feed sequence context. The proposed software-visible snapshot-register encoding is defined in `arm_fpga_interface.md` v0.5. The final RTL implementation, capture atomicity and tag-rollover behaviour remain to be verified.

A younger event may execute independent preparatory work while an older event is active, but must not use an inconsistent state view. Publication and retirement move forward in acceptance order.

Watermark progress is ordered by the FPGA's acceptance/event-tag order
within the active stream epoch. The source MoldUDP64 feed sequence is
retained as event context, but selected-instrument events may have
sequence gaps because the ARM filters other instruments after feed-wide
sequencing. Software must not require numerically consecutive feed
sequence values when checking FPGA progress. An event tag must not be
reused while any pending event, memory transaction or forwarding entry retains a
reference to it.

## 13.4 Publication and Retirement

Publication and retirement are distinct:

- **Publication** means every update belonging to an event is prepared and made visible as one logical state transition.
- **Retirement** means all required completion conditions for that event are satisfied, including successful write responses and required internal completion conditions.

DDR writes may remain outstanding after publication. The event must not retire merely because its input AXI-Stream frame was accepted or because its changes became visible through forwarding.

## 13.5 Non-book source-message boundary

The ARM accounts for ITCH `P`, `B` and `Q` source-message sequence positions but does not convert them into FPGA events. The order-book pipeline has no trade-statistics accumulator, Match Number ledger, trade-reversal operation or trade-contribution report dependency.

---

# 14. Forwarding Buffers and Hazard Detection

## 14.1 Selected Forwarding Structures

Four forwarding buffers are used:

| Buffer | Entry capacity | Contents |
|---|---:|---|
| Order-record forwarding buffer | 16 | Full 256-bit order-record version |
| Price-level forwarding buffer | 16 | Full 256-bit price-level-record version |
| Order-bucket forwarding buffer | 16 | Order hash bucket index and 11-bit new head |
| Price-bucket forwarding buffer | 16 | Price-level hash bucket index and 11-bit new head |

All four depths are provisional. Buffer-full conditions cause backpressure; a pending entry must never be overwritten.

The two record buffers store complete record images. Partial-field write merging is not used in the initial design.

## 14.2 Separate Version Entries

Each event update to a record receives a separate forwarding-buffer entry, even when several pending events update the same record.

Example:

```text
E1: Order 1001 -> Qty 500
E2: Order 1001 -> Qty 400
E3: Order 1001 -> Qty 350
```

The buffer may contain:

| Entry | Record | Event tag | Remaining quantity |
|---|---|---|---:|
| 0 | Order 1001 | E1 | 500 |
| 1 | Order 1001 | E2 | 400 |
| 2 | Order 1001 | E3 | 350 |

The design does not coalesce these versions in the initial implementation.

Every entry contains:
- Record/bucket index.
- Event tag.
- Stream-session context or epoch association.
- Complete record image or bucket-head update.
- Valid/prepared state.
- Publication eligibility state.
- Writeback state and transaction context where required.

## 14.3 Associative Search and Version Selection

The forwarding buffers use parallel associative (CAM-style) lookup.

For a record read requested by event `E_req`:

1. Compare the requested record index against all valid entries.
2. Ignore entries from an unrelated stream epoch.
3. Ignore versions belonging to younger events.
4. Ignore un-published versions.
5. Among matching published versions older than `E_req`, choose the version with the greatest applicable event age.
6. Forward that complete version.
7. If no applicable version exists, issue a DDR read.

The bucket forwarding buffers use the same rule for bucket index and bucket-head versions.

The search must not simply choose the most recently allocated entry. Event age and publication eligibility determine which version a request is allowed to observe.

## 14.4 Read-After-Write Handling

Before issuing a DDR read, the relevant forwarding buffer is searched.

- If a matching newest applicable published version exists, forward it and avoid a stale DDR read.
- If no matching version exists and no older in-flight event can still modify the lookup target or its chain, issue the DDR read.
- If an older event may still change the target key, bucket head or linked record, stall the dependent request until the older event publishes or the dependency is otherwise resolved.

A DDR read already in flight must not be consumed as authoritative if a conflicting older event publishes a newer version before the read is used. Hazard logic must stall, forward or reissue so stale data cannot overwrite the dependency view.

## 14.5 Buffer Entry Retention and Release

A forwarding entry must not be released merely because a write has been issued.

At minimum, release requires:
1. The corresponding DDR write has received a successful AXI write response.
2. Any older write-ordering hazard for that record/bucket has been resolved.
3. No unresolved younger event still requires the version as its dependency source.
4. The entry is no longer needed for publication or error accounting.

The first implementation should favour conservative retention over early reuse. If a forwarding buffer becomes full, apply backpressure rather than overwrite an entry.

## 14.6 Per-Buffer Writeback Ordering

Within each buffer, pending versions are committed in event order.

The order-record and price-level-record writeback sources can progress independently, but event retirement waits for every update required by that event.

Bucket-head updates are written to their corresponding BRAM bucket entry in event order for a given bucket index.

A common event tag and publication watermark coordinate the four structures. Independent buffer writeback does not imply independent event publication.

## 14.7 Round-Robin Arbitration

Read request arbitration:
- Order-record read source.
- Price-level-record read source.
- Round-robin selection when both are requesting and resources are available.

Write request arbitration:
- Order-record write source.
- Price-level-record write source.
- Round-robin selection, while preserving each buffer's eligible event order and same-record write ordering.

Read and write issuance are independent because AXI read and write address/data/response channels are separate. This does not guarantee that the DDR controller physically services them concurrently; they still share system memory resources.

## 14.8 Cross-Structure Publication

An event can affect order records, price-level records, hash bucket heads and global metadata.

The event tracker must know the complete set/count of updates required by that event. The event may be published only when:
- All required record versions have been prepared.
- All required bucket-head versions have been prepared.
- All required global metadata changes have been prepared.
- All event-specific validation and resource reservation steps have succeeded.

Global metadata changes are carried by an event-tagged pending metadata mechanism or an equivalent ordered register-update scheme. A younger event must see a coherent published state across record images, bucket heads and global metadata. No partial set of an event's updates may be exposed as a completed logical transition.

---

# 15. Resource Reservation and Backpressure

## 15.1 Reservation Before Mutation

The design uses read-only lookup and validation before state mutation.

After the actual event impact is known, a centralized reservation stage grants resources in event acceptance order. It reserves all required:
- Event-tracking entry.
- Order record, if required.
- Price-level record, if required.
- Order-record forwarding entries.
- Price-level-record forwarding entries.
- Order-bucket forwarding entries.
- Price-bucket forwarding entries.
- Global metadata journal/update capacity.

Only after every required resource is secured may the event prepare its state changes.

The reservation stage must include the effects of in-flight reservations when deciding whether a resource is available.

## 15.2 Resource Exhaustion

Distinguish temporary resource pressure from capacity exhaustion:

- Temporary forwarding-buffer, transaction or reservation pressure: stall and apply backpressure.
- Event-tracking queue full: deassert `TREADY`.
- Configured active order/price-level capacity reached with no legal resource reuse: report a capacity fault, invalidate `BOOK_VALID` if the event cannot be applied, and initiate recovery.
- A producer that violates AXI4-Stream stability while stalled: interface fault.

Do not wait indefinitely for a resource that cannot become available without first removing an active order or changing configured capacity.

## 15.3 AXI4-Stream Backpressure

The FPGA deasserts `TREADY` when it cannot safely accept another event frame.

While `TVALID=1` and `TREADY=0`, the upstream producer must keep `TVALID`, `TDATA`, `TKEEP` and `TLAST` stable.

No accepted event is silently dropped, overwritten or reordered.

The ARM may continue receiving the network feed while it buffers events in software. If its bounded queue overflows because the PL cannot accept events, the feed/book continuity is no longer guaranteed and recovery is required.

---

# 16. Initialization, Reset and Error Handling

## 16.1 Initialization Prerequisite

The PS DDR controller must be initialized and report ready before the PL initializes the record pools.

## 16.2 Initialization Sequence

1. Keep event acceptance disabled.
2. Keep `BOOK_VALID=0`.
3. Wait for DDR ready.
4. Initialize the 1,024 order records and construct the order free list.
5. Initialize the 1,024 price-level records and construct the price-level free list.
6. Clear all 2,048 order-ID bucket heads to NULL.
7. Clear all 2,048 price-level bucket heads to NULL.
8. Initialize BUY/SELL list heads and tails to NULL.
9. Initialize active counts to zero.
10. Clear event trackers, forwarding buffers, transaction trackers and pending metadata.
11. Wait for all DDR initialization write responses.
12. Report initialization complete and ready.
13. Keep `BOOK_VALID=0` until a trusted initial state/replay has been applied and the system's validity policy permits the book to be declared current.

Initialization completion is not identical to book validity.

## 16.3 Graceful Reset

1. ARM requests reset through the control interface.
2. FPGA stops accepting new events.
3. Accepted work is allowed to complete where safe.
4. Outstanding AXI reads and writes are drained/accounted for.
5. `BOOK_VALID` is cleared.
6. Event tracking, forwarding and transaction state are cleared.
7. Record pools, bucket tables and metadata are reinitialized.
8. FPGA reports ready.

## 16.4 Fatal-Error Recovery

Fatal errors include:
- Failed DDR read/write response affecting book state.
- Out-of-range pointer or invalid record state.
- Broken hash/FIFO/sorted-list invariants.
- Quantity or aggregate underflow/overflow.
- Event update that cannot be safely completed.
- Unrecoverable event pipeline/transaction tracking inconsistency.

Recovery policy:

1. Deassert `TREADY` and stop accepting new events.
2. Stop publishing further events.
3. Clear `BOOK_VALID`.
4. Capture the failing event tag, feed sequence and error code.
5. Discard unpublished younger work.
6. Drain/account for outstanding AXI transactions; do not abandon responses and reuse their IDs/buffers.
7. Reinitialize the record pools, bucket tables and global state.
8. Rebuild from a trusted replay/snapshot/recovery point.
9. Assert validity only after synchronization and ordered application are complete.

The initial design does not implement rollback of partially issued DDR updates. It invalidates and rebuilds instead.

## 16.5 Validity Ownership

- `FEED_VALID`: ARM-owned; indicates feed/session sequence continuity.
- `BOOK_VALID`: FPGA-owned; indicates that the displayed book is a trustworthy reconstruction.


The FPGA must not set `FEED_VALID`. The ARM must not infer `BOOK_VALID` from DMA completion or stream acceptance.

---

# 17. Structural Invariants

The following properties must hold whenever `BOOK_VALID=1`.

## 17.1 Order Records

1. Every active order ID is unique.
2. Every active order appears exactly once in the order-ID hash table.
3. Every active order appears exactly once in one price-level FIFO.
4. Every active order points to one valid active price-level record.
5. Order `SIDE` and `PRICE` match its referenced price-level record.
6. Active order quantity is greater than zero.
7. A record is not simultaneously ACTIVE and on the free list.

## 17.2 Price Levels

1. Every active price level appears exactly once in the price-level hash table.
2. Every active price level appears exactly once in the appropriate sorted side list.
3. Every active price level has at least one order.
4. `TOTAL_QTY` equals the sum of all queued order remaining quantities.
5. `ORDER_COUNT` equals the number of orders in its FIFO.
6. `QUEUE_HEAD` and `QUEUE_TAIL` are mutually consistent.
7. BUY price list is strictly descending.
8. SELL price list is strictly ascending.
9. A price level with zero active orders is removed.

## 17.3 Global State

During in-flight reservation:

\[
N_{free\_orders}+N_{reserved\_orders}+N_{active\_orders}=1024
\]

\[
N_{free\_levels}+N_{reserved\_levels}+N_{active\_levels}=1024
\]

When no reservation is in flight, the `RESERVED` counts are zero and
`FREE + ACTIVE = 1024` for each pool.

Also:
- `BUY_HEAD` identifies the best bid when the BUY side is non-empty.
- `SELL_HEAD` identifies the best ask when the SELL side is non-empty.
- Every pointer is validated before dereference.
- NULL is 1,024 and is never a record index.
- Published and retired watermarks are monotonic within a stream epoch.
- Event publication and retirement preserve acceptance order.
- A younger event never observes a partially published older event.

---

# 18. Verification Strategy

Cross-layer test IDs and system acceptance gates are coordinated by `../verification/verification_plan.md` v0.21. This section remains the detailed authority for PL data-structure, event, pipeline and AXI-memory verification.


Verification should progress from individual structures to event operations, pipeline behaviour and hardware integration.

## 18.1 Unit-Level Verification

Test independently:
- Pointer encoding and range validation.
- Order free list.
- Price-level free list.
- Order-ID hash function and collision chains.
- Price-level hash function and collision chains.
- Order bucket forwarding.
- Price bucket forwarding.
- Per-price FIFO insertion/removal.
- BUY and SELL sorted-list insertion/removal.
- Aggregate quantity and order-count arithmetic.
- Record-address calculation and four-beat transfer assembly.

## 18.2 Event-Level Verification

Directed tests must include:
- ADD first order on a side.
- ADD to an existing price level.
- ADD creating a new price level at head, middle and tail.
- Duplicate order ID.
- Partial and full CANCEL.
- Partial and full EXECUTE.
- EXECUTE using stored order price.
- EXECUTE_WITH_PRICE with source Printable `Y` and `N` both produces the same normalized book operation and displayed-quantity effect; the source metadata is not forwarded.
- DELETE after partial quantity changes.
- REPLACE to same price and to a different price.
- REPLACE when old level becomes empty.
- REPLACE when the price-level pool is at capacity.
- Unknown order ID.
- Zero/overlarge quantities.
- Empty BUY/SELL side and best-price validity.

## 18.3 Pipeline and Forwarding Verification

Test:
1. Multiple events updating the same order before DDR writeback completes.
2. Multiple events updating the same price level.
3. Multiple versions of one record in a forwarding buffer.
4. Newest-applicable-version selection by event age.
5. Forwarding-buffer full backpressure.
6. Same bucket updated by several events.
7. Bucket-head forwarding and chain-link forwarding together.
8. Global metadata changes on consecutive events.
9. Event publication only after all required structures are prepared.
10. In-order retirement despite out-of-order DDR response arrival.
11. A delayed older event preventing an unsafe younger publication.
12. Error while younger events are in flight.

## 18.4 AXI Memory Verification

Use a memory model with configurable/random wait states.

Test:
- Four outstanding reads and four outstanding writes.
- Independent read and write issuance.
- Round-robin arbitration fairness.
- Four-beat full-record reads/writes.
- Record-base alignment and address calculation.
- AXI ID/context response routing.
- Different response arrival orders.
- Same-record write-after-write ordering.
- Read-after-write forwarding.
- No stale DDR read consumed after a conflicting update publishes.
- Failed read and write responses.
- Initialization completion waits for all write responses.
- Reset/fault drain while multiple transactions are outstanding.

## 18.5 Reference-Model Comparison

Build an independent Python order-book model. It should use simple software structures and should not duplicate the RTL's hash-table or linked-list implementation.

Feed identical ordered normalized events to the Python model and RTL. Compare after each retired event or selected checkpoint:

- Active order IDs.
- Order side, price and remaining quantity.
- Price-level set.
- Aggregate quantities and order counts.
- FIFO order at each price.
- Sorted BUY/SELL price lists.
- Best bid, best ask and spread.
- Active/free record counts.
- Validity and error status.

Randomized tests should include reproducible seeds and be supplemented with directed edge cases.

## 18.6 Assertions

At minimum, SystemVerilog assertions/checkers should cover:
- Valid pointer before every dereference.
- No duplicate active order ID.
- No record simultaneously active and free.
- FIFO link symmetry.
- Sorted price-list ordering.
- Aggregate/count consistency.
- Free plus active count equals capacity.
- Stable AXI stream payload while stalled.
- No overwrite of valid forwarding-buffer entries.
- Event publication follows acceptance order.
- Event retirement follows acceptance order.
- No younger event uses an unpublished older version.
- Every outstanding AXI ID has exactly one live transaction context.

---

# 19. Performance Measurement

The following targets are inherited from the SRD and remain provisional:

| Metric | Initial target | Stretch target |
|---|---:|---:|
| PL clock | 100 MHz | 200 MHz |
| Sustained event throughput | 1 million events/s | 10 million events/s |
| Active orders | 1,024 | 4,096 after capacity redesign |
| Processing latency | Measure and characterize | Optimize and characterize |

Measure:
- Events accepted, published and retired per second.
- Event initiation interval.
- Acceptance-to-retirement latency distribution.
- Order and price hash-chain maximum/average length.
- Sorted-list traversal length.
- DDR reads/writes per event.
- Read/write burst efficiency and observed bandwidth.
- Event queue occupancy.
- Occupancy of each forwarding buffer.
- `TREADY` stall cycles.
- Number of in-flight reads and writes.
- LUT, FF, BRAM and DSP utilization.
- Setup/hold timing, WNS and TNS.

Separate the functional event-engine rate from PS/DMA transfer overhead and full end-to-end throughput.

The design must not claim the initial or stretch target until repeatable simulation/hardware measurements demonstrate it with a documented event mix and book occupancy.

---

# 20. Implementation Sequence

The recommended implementation sequence is:

1. Freeze record field slices, pointer constants and address calculations.
2. Build the DDR AXI master and a memory testbench with four-beat records.
3. Implement and verify the two free lists.
4. Implement the two hash tables and collision chains.
5. Implement price-level sorted lists and per-level FIFO queues.
6. Implement the six book operations in a single-event functional baseline.
7. Build the independent Python reference model and compare every event.
8. Add the event-tracking queue and progress watermarks.
9. Add in-order resource reservation and event publication.
10. Add record and bucket forwarding buffers.
11. Add hazard detection and multiple events in flight.
12. Enable the four-outstanding-read/four-outstanding-write transaction scheme.
13. Integrate the normalized ARM–FPGA event interface and control/status registers.
14. Validate on the Arty Z7-20 and measure performance.

The single-event baseline is a verification milestone. The selected final design direction still includes multiple events in flight with dependency-correct publication and retirement.

---

# 21. Open Implementation Items

| ID | Item | Required action |
|---|---|---|
| OI-OB-01 | Exact BRAM primitive/banking and port configuration for bucket tables | Select and verify in Vivado |
| OI-OB-02 | Exact base addresses and AXI address width | Assign from implemented PS/PL memory map |
| OI-OB-03 | Detailed global metadata journal and reservation-state RTL | Define fields, update rules and hazards |
| OI-OB-04 | Event-tag wrap/age comparison | Proposed drain-and-new-session rollover rule is in `arm_fpga_interface.md` v0.5; implement and verify wrap-safe RTL behaviour |
| OI-OB-05 | Forwarding-buffer exact entry format and release logic | Specify valid/published/writeback/dependency states |
| OI-OB-06 | Maximum updates per event and preflight reservation counts | Derive for every event, including REPLACE |
| OI-OB-07 | Read-after-write handling for a DDR request already in flight | Specify stall/forward/reissue state machine |
| OI-OB-08 | AXI burst limits, IDs, response ordering and timeout policy | Freeze with the selected AXI master implementation |
| OI-OB-09 | Status/error output transport details | Define the initial progress/status path and defer bulk report ABI until a concrete non-trade use case requires it |
| OI-OB-10 | 4,096-order stretch architecture | Revisit record count, pointer width, buckets and storage |
| OI-OB-12 | Snapshot loader | Define only after provider recovery semantics are confirmed |

Identifier OI-OB-11 is intentionally unassigned in the current open-item register; the gap is retained for historical traceability and is not reused.

---

# References

The system-wide test identifiers, shared vectors, pass/fail evidence and milestone gates are coordinated by `../verification/verification_plan.md` v0.21.

1. Project `system_requirements.md` v0.11 — capacity, functional requirements, data integrity, backpressure, recovery and performance goals.
2. Project `market_data_protocol.md` v1.3 — Nasdaq TotalView-ITCH 5.0/MoldUDP64 mapping, normalized event contract, field widths, serialization and progress semantics.
3. Project `hardware_architecture.md` v0.10 — Zynq PS/PL partition, AXI interfaces, DDR3/BRAM placement, DMA and system recovery.
4. Project `data_flow.md` v0.7 — end-to-end event lifecycle, startup, backpressure, recovery, reset, operational modes and monitoring boundaries.
5. Project `software_architecture.md` v0.6 — ARM-side software responsibilities, feed processing, DMA/buffer ownership and recovery coordination.
6. AMD, Zynq-7000 SoC Technical Reference Manual (UG585) — PS DDR and PS–PL HP interfaces.
7. AMD, AXI Interconnect and AXI protocol documentation — memory-mapped transaction and data-width implementation details.

---

**End of document — Version 0.7**
