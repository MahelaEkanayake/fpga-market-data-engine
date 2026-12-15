# ARM–FPGA Interface Specification

**Project:** FPGA-Accelerated Real-Time Financial Market-Data Processing Engine
**Document:** `arm_fpga_interface.md`
**Version:** 0.5

**Status:** Proposed software/RTL ABI baseline — register offsets and handshake semantics proposed; Vivado integration and RTL verification pending
**Target platform:** Digilent Arty Z7-20 / Zynq-7020 (`XC7Z020-1CLG400C`)
**Control bus:** AXI4-Lite, proposed 32-bit register data width
**Event stream:** 256-bit AXI4-Stream, two beats per normalized event
**Date:** 15 December 2026

**Maintenance note:** Version 0.5 makes the 32-bit SPREAD encoding an explicit open decision (IF-16) and clarifies that no S2MM report area is reserved by the initial baseline. Version 0.4 removes obsolete trade-ledger report requirements and corrects the STATUS register map; version 0.3 aligned the proposed event and status ABI with protocol v1.2. It defines only the six supported book operations and ordered book-progress/status semantics; it remains proposed and unimplemented.

**Aligned documents:** `system_requirements.md` v0.11; `market_data_protocol.md` v1.3; `hardware_architecture.md` v0.10; `software_architecture.md` v0.6; `data_flow.md` v0.7; `order_book_design.md` v0.7

---

## Document Status and Conventions

This document defines the proposed contract between ARM Processing System (PS) software and FPGA Programmable Logic (PL). It covers the accelerator control/status register bank, DMA control separation, shared DDR buffer ownership, event-stream framing, progress watermarks, status snapshots, interrupts, recovery handshakes and optional future status-export requirements.

This is a design specification, not evidence that the register bank, DMA topology, interrupt routing or software drivers have been implemented.

The labels below distinguish current project behaviour from proposed interface details:

- **Selected project behaviour** — already established by the requirements, protocol or architecture baseline.
- **Proposed ABI** — a concrete register/handshake proposal for the first implementation; subject to review and RTL/Vivado confirmation.
- **Provisional** — a capacity or implementation detail that requires measurement or integration validation.
- **Open** — an item not sufficiently determined to define a final ABI.
- **Implemented / Verified** — use only after source code, hardware and repeatable test evidence exist.

### Revision history

| Version | Description |
|---|---|
| 0.5 | Recorded IF-16 as an open decision for SPREAD encoding and clarified the initial AXI4-Lite snapshot/status and optional future S2MM boundary. |
| 0.4 | Corrected STATUS bit 8 reservation and BOOK_VALID statement; removed obsolete trade-ledger report semantics from the initial interface baseline. |
| 0.3 | Aligned proposed event, validity and progress ABI with the six-operation book-only contract (`market_data_protocol.md` v1.1). |
| 0.2 | Aligned the proposed register, DMA, status-snapshot, interrupt, buffer-ownership and recovery ABI tests with `verification_plan.md` v0.3; verification of the proposed ABI remains pending, and report-path tests remain conditional on implementation of the report ABI. |
| 0.1 | Initial ARM–FPGA interface specification; separates accelerator AXI4-Lite control from AXI DMA control, proposes register map and command semantics, defines coherent snapshots, progress identity, DMA buffer ownership, interrupt classes and recovery handshakes. |

## Diagram references

Register, command, snapshot, interrupt and DMA-interface verification is coordinated by [Verification Plan](../verification/verification_plan.md) v0.22. The interface-specific test requirements remain listed in Section 11 of this document.

- ![PS–PL software and hardware interface topology](../../diagrams/12_ps_pl_interface.svg)
- ![DMA staging-slot and buffer ownership lifecycle](../../diagrams/13_dma_buffer_ownership.svg)
- ![Accelerator control and quiesce/drain state flow](../../diagrams/14_control_lifecycle.svg)
- ![Coherent status snapshot and progress reporting](../../diagrams/15_status_snapshot.svg)

The diagrams express logical interface relationships. They do not freeze the exact Vivado interconnect, address segments, clock domains, IRQ numbers or DMA IP configuration.

---

# 1. Purpose and Scope

## 1.1 Purpose

The purpose of this document is to define the software-visible and RTL-visible interface needed to operate the market-data FPGA engine. It converts the high-level PS/PL responsibilities into a specific candidate contract that can be implemented and verified independently on both sides.

The interface must preserve five distinctions:

1. Accelerator control/status registers are not the AXI DMA's own configuration registers.
2. A DMA transfer is not proof that the corresponding normalized events have been accepted, published or retired by the FPGA.
3. The ARM owns feed/test-source validity; the FPGA owns displayed-book validity and processing progress.
4. A quiesced ingress is not necessarily a drained processing pipeline.
5. A 59-byte canonical event, a 64-byte DDR staging slot, an AXI4-Stream event frame and a DMA batch are different units.

## 1.2 Scope

This document defines:

- The logical PS–PL interfaces and their responsibilities.
- A proposed 32-bit AXI4-Lite accelerator register map.
- Command, status, configuration and reset semantics.
- Pool base-address and capacity programming.
- The normalized-event DMA staging and stream-framing contract.
- DMA and CPU ownership transitions for shared DDR buffers.
- Progress-watermark identity and coherent status snapshots.
- Interrupt classes and software interrupt handling expectations.
- Optional future bulk S2MM status-export requirements, which are not part of the initial baseline.
- Startup, quiesce, drain, mode-change, reset and recovery sequences.

## 1.3 Outside scope

This document does not redefine the external MoldUDP64 or ITCH protocol, the normalized-event field layout, the internal order-book records, the PL DDR record-master microarchitecture, or the board's physical pin assignments. These remain owned by the protocol, order-book and hardware-architecture documents.

It also does not define a Linux DMA API, bare-metal BSP function names, an Ethernet stack, a final S2MM report byte layout, or a vendor-specific AXI DMA register map. Those depend on the selected software platform and Vivado IP configuration.

# 2. Interface Architecture and Ownership

## 2.1 Logical interfaces

The proposed interface uses the following distinct paths:

| Interface | Direction | Purpose | Software/hardware owner |
|---|---|---|---|
| Accelerator AXI4-Lite control/status | PS → PL writes; PL → PS reads | Configure mode/session/pools, issue commands, read status and snapshots | PL implements register bank; ARM control service accesses it |
| AXI DMA `S_AXI_LITE` control | PS → DMA registers | Configure MM2S/S2MM transfer channels and inspect DMA status | AXI DMA IP and its driver |
| AXI DMA MM2S memory master | DDR3 → DMA → stream | Read prepared event slots from DDR3 | DMA driver controls channel; DMA IP owns active transfer |
| MM2S AXI4-Stream output | DMA → PL framing adapter | Deliver fixed-width staging-slot bytes | DMA produces; PL adapter consumes |
| PL event AXI4-Stream ingress | Adapter → order-book engine | Deliver canonical two-beat normalized events | PL owns `TREADY` and event acceptance |
| PL record-memory AXI master | PL → PS HP path → DDR3 | Random access to order and price-level records | PL owns transactions; PS DDR controller owns external memory access |
| PL progress/status return path | PL → PS through accelerator AXI4-Lite snapshots | Ordered book progress, book validity, error context and selected diagnostics | Initial baseline; optional bulk S2MM export requires a separate approved revision |
| PL interrupt request | PL → PS interrupt controller/GIC | Significant accelerator events and fault notification | PL asserts source; ARM ISR acknowledges/services |
| DMA interrupts | DMA → PS interrupt controller/GIC | MM2S completion/error notification; S2MM only if optional future export is implemented | DMA IP asserts; ARM DMA service handles |

The accelerator register bank and the AXI DMA control register bank occupy separate PS-visible address regions. The AXI DMA driver must configure the DMA through the DMA IP's own control interface; the accelerator control service must not treat DMA registers as part of the accelerator register map.

## 2.2 Physical topology constraints

The logical topology is shown in [PS–PL Interface Topology](../../diagrams/12_ps_pl_interface.svg).

- The dedicated PL record-memory master uses a 64-bit AXI data path in the current design direction and accesses DDR through a Zynq PS HP interface.
- A 32-byte record is four 64-bit data beats.
- The event stream is 256 bits wide. The proposed AXI DMA memory-mapped data width is at least 256 bits for the 256-bit stream path; a width-conversion stage is required if the selected PS HP interface is 64 bits.
- The DMA memory master and the record-memory master are separate logical masters. They may be routed through a shared or separate HP/interconnect arrangement; that exact topology is not frozen.
- Both memory paths ultimately compete for the PS DDR controller and external DDR3 bandwidth.
- The accelerator control/status path is AXI4-Lite and does not carry event payloads or order-book records.

The final Vivado block design must confirm the data widths, address widths, burst settings, interconnect, selected HP port(s), clocking, reset and interrupt routing.

## 2.3 Ownership of validity and progress

| Signal/state | Authoritative owner | Interface behaviour |
|---|---|---|
| `TEST_SOURCE_VALID` | ARM software | Maintained by the test application after whole-file validation; not a PL-owned register and not an event field |
| `FEED_VALID` | ARM software | Maintained by the live-feed receiver after feed-wide sequence/session checks; not written by the PL |
| `BOOK_VALID` | FPGA PL | Read-only to software; software may request invalidation, but only PL changes the authoritative state |
| `LAST_ACCEPTED` | FPGA PL | Read-only progress watermark |
| `LAST_PUBLISHED` | FPGA PL | Read-only progress watermark |
| `LAST_RETIRED` | FPGA PL | Read-only progress watermark |
| `ACTIVE_MODE` | ARM coordinates; PL latches active mode | Software writes a staged mode and applies it while quiesced; PL returns active-mode readback |
| Stream-session ID | ARM assigns; PL validates | Written before resume; copied into event records and progress identity |

The PL may use a software-issued `QUIESCE` or `INVALIDATE_BOOK` command to respond to loss of source continuity. This does not transfer ownership of `FEED_VALID` or `TEST_SOURCE_VALID` to the PL.

# 3. Normalized Event and DMA Transfer Contract

## 3.1 Three representations and two boundaries

The protocol contract defines a **465-bit logical payload** serialized into a **59-byte canonical event image**. The final seven padding bits in the canonical image are zero.

The proposed DDR staging format places each canonical image into a **64-byte slot**: bytes 0–58 contain the canonical image and bytes 59–63 are five zero slot-padding bytes. The five slot-padding bytes are not part of the normalized event and do not change the protocol contract.

A DMA transfer may contain multiple 64-byte slots. The DMA transfer boundary is a batch boundary; it is not an individual event boundary.

## 3.2 Proposed MM2S staging rules

For the initial implementation:

- Each slot is 64 bytes and begins at a 64-byte-aligned address.
- Each slot contains exactly one canonical event image followed by five zero bytes.
- A batch contains `N` complete slots and has a byte length of `64 × N`.
- The software must not start a batch with a partial slot.
- The MM2S transfer length must be a whole multiple of 64 bytes.
- The PL staging-slot adapter counts two 256-bit beats per 64-byte slot.
- The adapter ignores/removes the five slot-padding bytes and constructs the exact per-event AXI4-Stream framing below.

The selected AXI DMA stream width and memory-mapped width must be confirmed in Vivado. The proposed implementation uses at least a 256-bit DMA memory-side data width for the 256-bit stream, followed by the required width conversion toward the 64-bit PS HP path. No claim is made that this configuration has already been built.

## 3.3 PL event AXI4-Stream framing

The order-book engine receives exactly two 256-bit beats per event:

| Beat | `TDATA` content | `TKEEP` | `TLAST` |
|---|---|---:|---:|
| 0 | Canonical serialized bytes 0–31, byte 0 in `TDATA[7:0]` | `0xFFFFFFFF` | 0 |
| 1 | Canonical serialized bytes 32–58 in byte lanes 0–26; lanes 27–31 zero | `0x07FFFFFF` | 1 |

For an accepted beat, `TVALID && TREADY` must be true on the active stream clock edge. While `TVALID=1` and `TREADY=0`, the producer must hold `TVALID`, `TDATA`, `TKEEP` and `TLAST` stable.

The adapter must generate `TLAST=1` on the second beat of **each event**, not merely on the last beat of the DMA batch. It must validate that batch length corresponds to an integral number of 64-byte slots. Unexpected short/long transfers, incomplete slots or invalid slot padding are framing errors and must not be converted into valid events.

The logical event is accepted only after the complete two-beat frame has been received, its framing is validated, and an event-tracker entry/storage context has been reserved. Acceptance of the first beat alone is not acceptance of the event.

## 3.4 Input batch accounting

The ARM DMA manager records, for every MM2S submission:

- Stream-session ID.
- DDR buffer address and byte length.
- Number of 64-byte slots/events in the batch.
- First/last source event identity represented by the batch, where known.
- DMA channel/transfer identity.
- Submission timestamp and completion/error result.
- Software buffer ownership state.

The software must not infer event acceptance count from MM2S completion alone. The PL `LAST_ACCEPTED` watermark is authoritative for complete event acceptance.

# 4. Shared DDR3 Buffer and DMA Ownership

## 4.1 DDR regions

The ARM memory map must reserve non-overlapping DDR regions for at least:

| Region | Primary user | Notes |
|---|---|---|
| Event staging slots | ARM writes; MM2S reads | 64-byte slots; no CPU mutation while DMA owns a buffer |
| Order-record pool | PL record-memory master | Initial logical capacity 1,024 × 32 bytes |
| Price-level-record pool | PL record-memory master | Initial logical capacity 1,024 × 32 bytes |
| Optional future status-export buffers | S2MM writes; ARM reads | Not reserved by the initial baseline; add only with a separately approved S2MM status-export ABI |
| Live-feed recovery buffer | ARM software | Bounded capacity; size/overflow policy open |
| Software/diagnostic buffers | ARM software | Must not overlap PL pools or active DMA regions |

The ARM must configure and retain a memory-region table containing each region's base, size, alignment and owner. PL pool base addresses are passed through the accelerator configuration registers. The actual DDR physical addresses are assigned by the software memory map/linker or operating-system allocator and are not hard-coded by this specification.

## 4.2 Proposed buffer ownership lifecycle

The event staging-buffer lifecycle is:

`FREE → CPU_PREPARING → READY_FOR_DMA → DMA_OWNED → DMA_COMPLETE → RECLAIMABLE → FREE`.

The transitions mean:

| State transition | Required condition |
|---|---|
| `FREE → CPU_PREPARING` | ARM buffer manager allocates an available region |
| `CPU_PREPARING → READY_FOR_DMA` | All slots are complete, serialized, validated and length/alignment checked |
| `READY_FOR_DMA → DMA_OWNED` | Cache clean/flush and required memory barrier completed; MM2S submission accepted by the DMA driver/IP |
| `DMA_OWNED → DMA_COMPLETE` | MM2S transfer completed successfully or was resolved by the documented error/reset path |
| `DMA_COMPLETE → RECLAIMABLE` | DMA no longer reads the buffer; the transfer result and event-range accounting are recorded |
| `RECLAIMABLE → FREE` | No software diagnostics or retry policy still require the source bytes |

The buffer does **not** have to remain DMA-owned until `LAST_RETIRED` advances. The ARM can reclaim the source buffer after MM2S has stopped reading it. However, event identity/progress accounting must remain available independently until the corresponding events are accepted/retired or recovered.

## 4.3 Cache maintenance and memory barriers

The chosen software platform must supply the correct cache-maintenance APIs and memory attributes. The exact API names are intentionally not specified here.

For a non-coherent PS–PL HP path, the required logical sequence is:

1. CPU writes every staging slot.
2. CPU cleans/flushes the complete cache-line range covering the slots.
3. CPU executes the platform-required memory barrier.
4. CPU submits MM2S.
5. CPU does not modify the buffer while DMA owns it.
6. DMA completion/error is observed and recorded.
7. CPU reclaims the buffer only after the DMA channel has safely completed or terminated.

For S2MM receive buffers, the ARM prepares dedicated aligned destination buffers, applies the required pre-transfer cache policy, waits for successful DMA completion, then invalidates the relevant cache-line range before reading DMA-written bytes. CPU and DMA must not share cache lines with independently modified data.

Sharing DDR3 does not, by itself, prove cache coherence. The selected HP/interconnect/cache configuration must be verified by cache-staleness tests.

## 4.4 DMA operating mode

**Proposed Phase 1 choice:** AXI DMA Simple/Direct Register mode. It is the smallest initial software integration and fits a deterministic test-upload baseline.

The software driver must configure the MM2S source address and transfer byte length through the DMA IP's own control interface. The exact control-register offsets and bit fields are owned by the selected AXI DMA IP configuration/vendor driver, not duplicated in the accelerator register map in Section 5.

Scatter-gather mode is deferred until the simple-mode path is functionally verified and submission overhead or buffer scheduling measurements justify the additional descriptor-ring design.

A conservative initial implementation may keep one MM2S transfer active at a time. More than one outstanding transfer is a later optimization and requires explicit buffer-ring, batch ordering, completion and recovery verification.

## 4.5 DMA completion, event progress and buffer reclamation

These events are distinct:

| Signal/event | What it proves | What it does not prove |
|---|---|---|
| PC TCP upload complete | ARM received the test file bytes | File valid, DMA submitted or FPGA processed events |
| MM2S complete | DMA no longer needs the source buffer for that transfer | Every event accepted/published/retired |
| AXI4-Stream beat handshake | One stream beat transferred | Complete event acceptance unless the full frame completed and validated |
| `LAST_ACCEPTED` | Latest complete event accepted into PL tracking | Logical book update published or DDR writes retired |
| `LAST_PUBLISHED` | Complete logical event update is visible to younger dependent events | All backing-memory writes have completed; this is established by `LAST_RETIRED` |
| `LAST_RETIRED` | Required book-state write responses and transaction completion conditions succeeded in order | PC consumed the result or diagnostics |
| Optional future S2MM complete | DMA wrote the programmed status-export buffer | Status interpreted by ARM or all PL events retired |

The ARM must track DMA completion and PL event progress independently.

# 5. Accelerator AXI4-Lite Register Interface

## 5.1 Register-bank conventions

The following is the **proposed ABI address map v0.5**. Offsets are relative to the accelerator control/status peripheral base address assigned in the Vivado address editor. They are not absolute PS physical addresses.

| Property | Proposed convention |
|---|---|
| Register data width | 32 bits |
| Register alignment | 32-bit word aligned; offsets are multiples of four |
| Access | AXI4-Lite memory-mapped reads/writes |
| Address base | Assigned by Vivado; software obtains it from the BSP/device tree/platform configuration |
| Reset state | Safe/disabled state; default mode `INITIALIZATION`; input acceptance disabled; `BOOK_VALID=0` |
| Reserved bits | Read as zero; software writes zero |
| Write semantics | `RW`, `RO`, `WO/W1P` or `W1C` as identified in the tables |
| Multiword values | Read from the coherent snapshot bank, not independently from changing live values |

The accelerator control register block is distinct from the AXI DMA IP control register block. DMA registers are accessed through the DMA driver/IP address segment, not through these offsets.

## 5.2 Identity and capability registers

| Offset | Register | Access | Meaning |
|---:|---|---|---|
| `0x000` | `DEVICE_ID` | RO | Constant identifying this accelerator block; exact value assigned in RTL/package header |
| `0x004` | `ABI_VERSION` | RO | Register/interface ABI version; bits 31:16 = major, bits 15:0 = minor; software rejects unsupported major versions |
| `0x008` | `HW_VERSION` | RO | Hardware implementation revision; encoding assigned by RTL build process |
| `0x00C` | `CAPABILITY` | RO | Implemented feature bits |

Proposed `CAPABILITY` bits:

| Bit | Meaning |
|---:|---|
| 0 | Normalized-event MM2S ingress path present |
| 1 | Coherent status-snapshot bank present |
| 2 | Book-summary registers present |
| 3 | Optional future S2MM status-export path implemented |
| 4–31 | Reserved; read zero |

Capability bits report what the synthesized hardware actually implements. Software must not infer S2MM or functionality outside the six book operations merely because related registers are reserved in this specification.

## 5.3 Configuration registers

| Offset | Register | Access | Meaning |
|---:|---|---|---|
| `0x02C` | `MODE_CONFIG` | RW | Staged mode code to be applied while quiesced and drained |
| `0x034` | `STREAM_SESSION_ID_CONFIG` | RW | 32-bit ARM-assigned stream-session ID for the next active epoch |
| `0x038` | `ORDER_POOL_BASE_LO` | RW | Bits 31:0 of DDR physical base address for order records |
| `0x03C` | `ORDER_POOL_BASE_HI` | RW | Bits 63:32 of order-record base address |
| `0x040` | `PRICE_POOL_BASE_LO` | RW | Bits 31:0 of DDR physical base address for price-level records |
| `0x044` | `PRICE_POOL_BASE_HI` | RW | Bits 63:32 of price-level base address |
| `0x048` | `ORDER_POOL_CAPACITY` | RW | Configured order-record count |
| `0x04C` | `PRICE_LEVEL_CAPACITY` | RW | Configured price-level-record count |
| `0x050` | `CONFIG_STATUS` | RO | Validation/application state of staged configuration |

Proposed mode encoding:

| Value | Mode |
|---:|---|
| 0 | `INITIALIZATION` |
| 1 | `FUNCTIONAL_TEST` |
| 2 | `LIVE_MARKET_DATA` |
| 3 | `MAINTENANCE` |
| 4–255 | Reserved; reject |

The ARM owns global mode coordination. `MODE_CONFIG` is only a staged request; `ACTIVE_MODE` is the PL readback after a successful apply. The PL does not set `FEED_VALID` or `TEST_SOURCE_VALID`.

Initial pool capacities are 1,024 order records and 1,024 price-level records. They are limited by the synthesized design parameters. The 4,096-order stretch goal requires a separate pointer-width, memory-map, capacity and resource review; software must not assume that writing 4,096 to these registers expands the hardware.

Pool base addresses must be 32-byte aligned because each record occupies 32 bytes. The entire configured range (`capacity × 32`) must fit in the reserved DDR region, not wrap the physical address width and not overlap any other pool, DMA staging region, recovery buffer, software allocation or optional future status-export buffer if that capability is separately approved.

The PL validates the staged configuration when `APPLY_CONFIG` is issued. Proposed `CONFIG_STATUS` bits are: bit 0 `CONFIG_VALID`; bit 1 `ORDER_BASE_ALIGNED`; bit 2 `PRICE_BASE_ALIGNED`; bit 3 `CAPACITIES_SUPPORTED`; bit 4 `POOL_RANGES_NONOVERLAP` (order pool versus price-level pool); and bit 5 `CONFIG_APPLIED`. Bits 31:6 are reserved. The PL can check the two programmed pool ranges against each other; ARM software must also validate that they do not overlap event staging, recovery buffers or any optional future status-export buffers.

## 5.4 Command register

| Offset | Register | Access | Meaning |
|---:|---|---|---|
| `0x020` | `COMMAND` | WO/W1P | Write-one pulse commands; reads return zero |

Proposed command bits:

| Bit | Command | Required behaviour |
|---:|---|---|
| 0 | `INIT_REQUEST` | Initialize record pools, bucket tables, event/forwarding state and metadata after valid configuration and DDR readiness |
| 1 | `QUIESCE_REQUEST` | Stop accepting new complete event frames at an event boundary; do not discard an accepted partial frame |
| 2 | `RESUME_REQUEST` | Re-enable event acceptance when initialization/configuration/session checks pass and no fault is active |
| 3 | `GRACEFUL_RESET_REQUEST` | Quiesce, drain, invalidate book and reinitialize according to the defined reset sequence |
| 4 | `INVALIDATE_BOOK_REQUEST` | Request PL to clear `BOOK_VALID`; PL remains the authoritative owner |
| 5 | `APPLY_CONFIG` | Validate and latch staged mode, session ID, pool base addresses and capacities while safely quiesced/drained |
| 6–31 | Reserved | Write zero |

A command is a pulse, not a persistent control bit. Software must poll the relevant status/acknowledgement result or receive the corresponding interrupt. A command issued in an illegal state is rejected and recorded; it must not silently change active state. Commands are serialized: software issues one state-changing command and waits for its accepted/completed result before issuing another, except where an explicitly documented recovery sequence says otherwise.

The PL must not abandon outstanding record-memory AXI transactions when entering reset. The `GRACEFUL_RESET_REQUEST` cannot complete until the hardware has resolved the required accepted work and memory transactions, or reported a fault that requires reconstruction.

## 5.5 Status registers

| Offset | Register | Access | Meaning |
|---:|---|---|---|
| `0x024` | `STATUS` | RO | Current accelerator state flags |
| `0x028` | `ACTIVE_MODE` | RO | Mode currently latched by PL |
| `0x030` | `ACTIVE_STREAM_SESSION_ID` | RO | Session ID against which incoming events are checked |

Proposed `STATUS` bit definitions:

| Bit | Name | Meaning |
|---:|---|---|
| 0 | `INIT_DONE` | PL initialization completed successfully |
| 1 | `BUSY` | PL has internal processing or initialization work in progress |
| 2 | `QUIESCED` | No new complete event frame will be accepted; ingress is stopped at a legal frame boundary |
| 3 | `DRAINED` | All previously accepted events are retired; event tracker, forwarding/writeback dependencies and outstanding DDR transaction responses are empty/accounted for |
| 4 | `FAULT` | Fatal or latched accelerator fault requires software recovery handling |
| 5 | `BOOK_VALID` | PL-owned displayed-book validity |
| 6 | `SNAPSHOT_VALID` | A coherent status snapshot is available for reading |
| 7 | `CONFIG_VALID` | Active configuration passed validation and was applied |
| 8–31 | Reserved | Read zero |

`QUIESCED` and `DRAINED` are deliberately separate. `QUIESCED=1` proves the input side has stopped accepting new event frames; it does not prove existing work has completed. `DRAINED=1` is stronger and must include all in-flight event contexts and DDR transaction responses. Watermark equality by itself is not sufficient if event-tracker, forwarding/writeback dependency or DDR transaction-response bookkeeping remains outstanding.

`BOOK_VALID` is read-only. Software must use `INVALIDATE_BOOK_REQUEST` when the ARM detects a loss of source continuity or another condition that makes the book untrustworthy. The PL clears the flag and reports completion/status. Neither DMA completion nor feed recovery alone causes `BOOK_VALID` to become true.

## 5.6 Snapshot and interrupt registers

| Offset | Register | Access | Meaning |
|---:|---|---|---|
| `0x058` | `IRQ_STATUS` | RO | Sticky PL interrupt-source state |
| `0x05C` | `IRQ_ENABLE` | RW | Per-source interrupt enable mask |
| `0x060` | `IRQ_ACK` | WO/W1C | Write ones to clear acknowledged sticky interrupt bits |
| `0x064` | `ERROR_ACK` | WO/W1P | Acknowledge/clear captured first-error context after software has recorded it |
| `0x068` | `SNAPSHOT_COMMAND` | WO/W1P | Capture or release coherent status snapshot |
| `0x06C` | `SNAPSHOT_STATUS` | RO | Snapshot state: busy/valid/error |
| `0x070` | `SNAPSHOT_ID` | RO | Monotonic snapshot generation identifier |

`SNAPSHOT_COMMAND` bit 0 requests capture; bit 1 releases the current snapshot. Other bits are reserved. A capture request while a snapshot is already valid is rejected until the current snapshot is released. `SNAPSHOT_STATUS` bit 0 reports `SNAPSHOT_BUSY`, bit 1 reports `SNAPSHOT_VALID`, and bit 2 reports `SNAPSHOT_ERROR`; all other bits are reserved.

`IRQ_STATUS` is sticky until the corresponding bit is written to `IRQ_ACK`. The physical interrupt output is asserted when at least one enabled pending source is active. Exact IRQ_F2P wiring and GIC interrupt IDs are assigned by the Vivado/platform configuration and are not encoded in this register map.

## 5.7 Proposed interrupt-source bits

| Bit | Source | Meaning |
|---:|---|---|
| 0 | `IRQ_FATAL_FAULT` | Fatal PL fault latched |
| 1 | `IRQ_INIT_DONE` | Initialization completed or failed |
| 2 | `IRQ_QUIESCE_DRAIN` | Quiesce/drain state changed to the requested terminal state |
| 3 | `IRQ_PROGRESS` | Coalescible watermark/progress notification; not one interrupt per event |
| 4 | `IRQ_REPORT` | Report queue threshold or report availability, only when report capability exists |
| 5 | `IRQ_REPORT_FAULT` | Report overflow/protocol fault, only when report capability exists |
| 6–31 | Reserved | Read zero |

DMA MM2S and S2MM completion/error interrupts are generated by the AXI DMA IP and use the DMA driver's own status/acknowledgement path. They are not bits in the accelerator's `IRQ_STATUS` register.

# 6. Coherent Status Snapshot and Progress ABI

## 6.1 Snapshot protocol

Progress tags, feed sequence numbers, event counters, occupancies and book summary values can change while software is reading them. Software must not assemble a status record from unrelated live multiword reads.

The proposed coherent snapshot handshake is:

1. Software writes `CAPTURE` to `SNAPSHOT_COMMAND`.
2. PL latches all snapshot-bank values from one logically consistent capture point.
3. PL sets `SNAPSHOT_VALID` and advances `SNAPSHOT_ID`.
4. Software reads the snapshot bank, including all low/high register pairs.
5. Software records `SNAPSHOT_ID` with the resulting software status object.
6. Software writes `RELEASE` before requesting another snapshot.

While a snapshot is valid, its data bank remains unchanged. If capture cannot be completed, the PL sets a snapshot error and does not expose a partially updated snapshot. The PL may continue processing while the snapshot bank is held; it must not block the event pipeline merely because software is reading the frozen snapshot.

## 6.2 Snapshot-bank register map

All multiword values below are captured atomically into the snapshot bank. Low and high words are separate 32-bit registers; software reads them only after `SNAPSHOT_VALID=1`.

| Offset | Register | Width | Meaning |
|---:|---|---:|---|
| `0x100` | `SNAP_STREAM_SESSION_ID` | 32 | Epoch associated with the snapshot |
| `0x104` | `LAST_ACCEPTED_TAG` | 32 | Event tag of latest accepted event |
| `0x108` | `LAST_ACCEPTED_FEED_SEQ_LO` | 32 | Low word of its source feed sequence |
| `0x10C` | `LAST_ACCEPTED_FEED_SEQ_HI` | 32 | High word of its source feed sequence |
| `0x110` | `LAST_PUBLISHED_TAG` | 32 | Event tag of latest published event |
| `0x114` | `LAST_PUBLISHED_FEED_SEQ_LO` | 32 | Low word of its source feed sequence |
| `0x118` | `LAST_PUBLISHED_FEED_SEQ_HI` | 32 | High word of its source feed sequence |
| `0x11C` | `LAST_RETIRED_TAG` | 32 | Event tag of latest retired event |
| `0x120` | `LAST_RETIRED_FEED_SEQ_LO` | 32 | Low word of its source feed sequence |
| `0x124` | `LAST_RETIRED_FEED_SEQ_HI` | 32 | High word of its source feed sequence |
| `0x128` | `PROGRESS_VALID_FLAGS` | 32 | Bit 0 accepted watermark valid; bit 1 published valid; bit 2 retired valid; other bits reserved |
| `0x140–0x15C` | Event counters | 64 each | Accepted, published, retired and rejected counters, low word then high word |
| `0x160` | `EVENT_TRACKER_OCCUPANCY` | 32 | Current event tracker occupancy |
| `0x164` | `ORDER_FORWARD_OCCUPANCY` | 32 | Order-record forwarding-buffer occupancy |
| `0x168` | `PRICE_FORWARD_OCCUPANCY` | 32 | Price-level forwarding-buffer occupancy |
| `0x16C` | `ORDER_BUCKET_FORWARD_OCCUPANCY` | 32 | Order hash-bucket forwarding-buffer occupancy |
| `0x170` | `PRICE_BUCKET_FORWARD_OCCUPANCY` | 32 | Price hash-bucket forwarding-buffer occupancy |
| `0x174` | `OUTSTANDING_READS` | 32 | Current PL record-memory reads outstanding |
| `0x178` | `OUTSTANDING_WRITES` | 32 | Current PL record-memory writes outstanding |
| `0x180` | `ACTIVE_ORDER_COUNT` | 32 | Current active orders |
| `0x184` | `FREE_ORDER_COUNT` | 32 | Free order records |
| `0x188` | `RESERVED_ORDER_COUNT` | 32 | Reserved order records |
| `0x18C` | `ACTIVE_PRICE_LEVEL_COUNT` | 32 | Current active price levels |
| `0x190` | `FREE_PRICE_LEVEL_COUNT` | 32 | Free price-level records |
| `0x194` | `RESERVED_PRICE_LEVEL_COUNT` | 32 | Reserved price-level records |
| `0x1C0` | `BOOK_SUMMARY_FLAGS` | 32 | Empty-side and summary-valid flags |
| `0x1C4` | `BEST_BID_PRICE` | 32 | Best bid price; valid only when BUY side non-empty |
| `0x1C8` | `BEST_BID_QTY_LO` | 32 | Low word of best-bid aggregate quantity |
| `0x1CC` | `BEST_BID_QTY_HI` | 32 | High word of best-bid aggregate quantity |
| `0x1D0` | `BEST_ASK_PRICE` | 32 | Best ask price; valid only when SELL side non-empty |
| `0x1D4` | `BEST_ASK_QTY_LO` | 32 | Low word of best-ask aggregate quantity |
| `0x1D8` | `BEST_ASK_QTY_HI` | 32 | High word of best-ask aggregate quantity |
| `0x1DC` | `SPREAD` | 32 | Provisional best-ask minus best-bid summary; encoding is not frozen until IF-16 is resolved |

The event-counter group is ordered as follows: `EVENTS_ACCEPTED` at `0x140/0x144`, `EVENTS_PUBLISHED` at `0x148/0x14C`, `EVENTS_RETIRED` at `0x150/0x154`, and `EVENTS_REJECTED` at `0x158/0x15C`. Each pair is low word then high word.

`BOOK_SUMMARY_FLAGS` bit 0 indicates BUY empty; bit 1 indicates SELL empty; bit 2 indicates summary fields valid for the captured book version. Other bits are reserved. A missing best price is represented by the corresponding empty-side flag, not by assuming price zero is a sentinel.

The exact full performance-counter set can grow by ABI version. The initial snapshot map contains the minimum counters needed to correlate event progress and resource use. Counters should be monotonic and saturating rather than silently wrapping; counter clear/reset behaviour must be separated from order-book reset.

## 6.3 Watermark interpretation

Within one active stream-session epoch:

`LAST_RETIRED ≤ LAST_PUBLISHED ≤ LAST_ACCEPTED`

The ordering relation is defined by the FPGA's in-order event-tag progression, not by consecutive feed sequence values. Selected-instrument events can have gaps in their source feed sequence because the ARM processes the complete feed sequence before filtering other instruments.

Each progress identity is the tuple:

`(STREAM_SESSION_ID, EVENT_TAG, SOURCE_FEED_SEQUENCE)`.

- `LAST_ACCEPTED` means the complete event frame was accepted and assigned a tracking context.
- `LAST_PUBLISHED` means the complete logical state transition is visible to eligible younger events.
- `LAST_RETIRED` means all required book-state memory write responses and event-specific completion conditions succeeded.

No software component may treat DMA completion, `TVALID/TREADY` on a single beat, `LAST_ACCEPTED` or `LAST_PUBLISHED` as a substitute for `LAST_RETIRED`.

## 6.4 Event-tag and stream-session rollover

The event tag is 32-bit and must not be reused while any event tracker, memory transaction or forwarding entry retains a reference to it. If optional future status-export records are implemented, their references must also be retired before tag reuse. Raw event-tag comparisons across wrap are unsafe without epoch handling.

**Proposed rule:** before event-tag wrap could make age comparisons ambiguous, the ARM requests quiescence, waits for `DRAINED=1`, assigns a new unused stream-session ID, applies that new session while quiesced, resets/reinitializes the event-tag sequence as defined by the PL, and then resumes. Session IDs must not be reused while stale DMA buffers, snapshots or other objects from the previous session can still arrive.

A source-mode transition or destructive reconstruction also requires a new stream-session ID. The event payload's 32-bit `STREAM_SESSION_ID` must match `ACTIVE_STREAM_SESSION_ID`; stale-epoch events are rejected before book mutation.

# 7. Error Capture and Diagnostics

## 7.1 First-error capture

The PL should capture the first fatal error context and retain it until software acknowledges it through `ERROR_ACK`. Later error occurrences may increment counters but must not overwrite the primary diagnostic before software has recorded it.

Proposed snapshot-independent error registers:

| Offset | Register | Meaning |
|---:|---|---|
| `0x200` | `ERROR_CODE` | Error class/code; zero means no captured error |
| `0x204` | `ERROR_SOURCE` | Pipeline/ingress/record-memory subsystem source; optional future status-export source only if implemented |
| `0x208` | `ERROR_EVENT_TAG` | Event tag associated with error, if any |
| `0x20C` | `ERROR_FEED_SEQ_LO` | Low word of source feed sequence |
| `0x210` | `ERROR_FEED_SEQ_HI` | High word of source feed sequence |
| `0x214` | `ERROR_EVENT_INFO` | Event type and pipeline state fields |
| `0x218` | `ERROR_ORDER_ID_LO` | Low word of order ID, if relevant |
| `0x21C` | `ERROR_ORDER_ID_HI` | High word of order ID, if relevant |
| `0x220` | `ERROR_RECORD_INDEX` | Record index, or defined invalid value |
| `0x224` | `ERROR_AXI_INFO` | AXI transaction ID and response code, if relevant |

`ERROR_CODE` values must be defined in a shared RTL/software header. The initial taxonomy should distinguish malformed event/frame, unsupported event, stale session, invalid event semantics, duplicate/unknown order, capacity exhaustion, pointer/record invariant failure, AXI read/write response failure, transaction-tracker failure; an optional future status-export fault is applicable only if that separate capability is implemented. Exact numeric encodings are an implementation freeze item, not assigned here. `ERROR_ACK` clears the captured first-error record after software has saved it; it does not clear `STATUS.FAULT`, restore `BOOK_VALID` or resume input. A latched fatal fault is cleared only by the documented recovery/reinitialization sequence.

Software should capture the complete error context and a coherent status snapshot before acknowledging the error. Clearing diagnostic state must not set `BOOK_VALID` or resume acceptance by itself.

## 7.2 Validity handling

- On a live feed gap, ARM clears its own `FEED_VALID`, stops scheduling later normalized events, requests PL quiescence and requests book invalidation.
- On invalid test data, ARM leaves `TEST_SOURCE_VALID=0` and must not submit the file.
- On PL internal consistency/memory fault, PL sets `FAULT`, clears `BOOK_VALID`, stops accepting unsafe work and records diagnostic context.
- `BOOK_VALID` is the only PL-owned book-state validity indicator defined by this interface; there is no separate trade-statistics validity domain.
- Recovery is complete only after source continuity/trusted starting state, PL reconstruction and required MM2S/input-buffer ownership are re-established.

# 8. Optional Future Bulk Status Export (S2MM)

## 8.1 Initial book-only status strategy

The initial six-book-operation functional milestone can use the AXI4-Lite snapshot bank for progress, errors, book summary and selected counters. An S2MM report stream is not required merely to read those status values.

An S2MM output path is not required by the current six-operation book-only baseline. Progress, errors and coherent book status are initially exposed through the defined control/status mechanism. Any future bulk-output path requires a separate approved requirement.

## 8.2 Progress and status delivery

The initial book-only baseline exposes ordered progress watermarks, book validity, error context and selected book summary through the coherent AXI4-Lite snapshot/status mechanism. `LAST_ACCEPTED`, `LAST_PUBLISHED` and `LAST_RETIRED` are interpreted within the active stream-session epoch and must not be conflated with DMA completion.

A later bulk report/S2MM channel is not required for the initial six-operation baseline. It may be introduced only through a separately approved interface revision with an explicit book-status/progress purpose, record format, ownership, buffering and error policy. No trade-contribution or ledger-acknowledgement record exists in this project.

## 8.3 Snapshot retention and notification

A coherent snapshot remains stable until software releases it according to the snapshot command protocol. A progress notification may be coalesced only when a later monotonic watermark supersedes it and software can still obtain the complete status from the snapshot bank. Diagnostic first-error context remains sticky until acknowledged; acknowledgement does not restore `BOOK_VALID` or resume event acceptance.

# 9. Required Software Sequences

## 9.1 Initial configuration and initialization

1. Initialize PS clocks, MIO and DDR through the selected boot/platform flow.
2. Confirm that the PL bitstream is loaded, accelerator clocks/resets are released and both AXI control apertures are accessible.
3. Read `DEVICE_ID`, `ABI_VERSION`, `HW_VERSION` and `CAPABILITY`; reject an unsupported ABI major version.
4. Verify the software DDR region map and reserve non-overlapping staging, order-pool, price-pool and recovery areas.
5. Ensure no DMA transfer is active and request/confirm PL quiescence.
6. Write staged pool base addresses and capacities, staged operating mode and a new stream-session ID.
7. Issue `APPLY_CONFIG`; wait for `CONFIG_VALID` and verify `ACTIVE_MODE`/`ACTIVE_STREAM_SESSION_ID` readback.
8. Issue `INIT_REQUEST`; wait for `INIT_DONE` or `FAULT`.
9. Capture a coherent status snapshot and verify empty/initialized pool state.
10. Establish the mode-specific trusted starting state. Do not infer live `BOOK_VALID` solely from `INIT_DONE`.
11. Issue `RESUME_REQUEST` only when source validation/synchronization and PL readiness conditions are satisfied.

## 9.2 Functional-test batch submission

1. Receive and validate the complete test-vector container over TCP.
2. Set ARM-owned `TEST_SOURCE_VALID` only after all file-level checks succeed.
3. Normalize and serialize events to the exact 59-byte canonical image.
4. Place each image in a 64-byte aligned slot and zero the five slot-padding bytes.
5. Clean/flush the cache range and execute the platform memory barrier.
6. Configure MM2S through the AXI DMA driver with the first slot address and `64 × N` transfer length.
7. Mark the buffer `DMA_OWNED` after successful submission.
8. Observe MM2S completion/error independently from the PL progress watermarks.
9. Capture a coherent status snapshot and compare accepted/published/retired progress with the batch's expected event range.
10. Reclaim the source buffer after DMA no longer reads it; retain separate event-range accounting until the PL has retired or recovery has accounted for the events.

## 9.3 Live-feed gap

1. ARM detects a feed-wide MoldUDP64 continuity problem before selected-instrument filtering.
2. Clear ARM-owned `FEED_VALID` and stop scheduling later selected-instrument events.
3. Request PL `QUIESCE`; request `INVALIDATE_BOOK` so PL clears `BOOK_VALID`.
4. Preserve bounded post-gap feed data in the ARM recovery buffer and request retransmission where available.
5. Confirm the PL's accepted/published/retired position and whether already submitted DMA batches completed or require recovery.
6. Recover/reconcile the feed stream without duplicate or missing selected events.
7. Establish a trusted book state via reinitialization/snapshot/replay procedure.
8. Apply a new stream-session ID if the stream epoch or tag identity is reset; verify readback.
9. Resume only after feed validity, book synchronization and DMA ownership agree.

## 9.4 Graceful stop, mode change or reset

1. Stop scheduling new DMA batches.
2. Request PL quiescence.
3. Wait for `QUIESCED=1`.
4. Continue monitoring until `DRAINED=1`; verify no active MM2S transfer or unresolved transaction remains.
5. Capture and record the final coherent progress/error snapshot.
6. For destructive reset/reconstruction, ensure `BOOK_VALID=0` and issue the reset/init sequence.
7. Apply new mode/session configuration while quiesced/drained.
8. Initialize/rebuild the book and re-establish the appropriate source validity.
9. Resume event acceptance only after all prerequisites are met.

## 9.5 MM2S or stream-framing error

1. Stop submitting additional batches.
2. Capture DMA channel status, buffer/transfer identity and PL error/progress snapshot.
3. Do not blindly resubmit the entire failed batch; some complete events may already have been accepted.
4. Resolve the DMA channel using the selected IP driver's documented halt/reset/recovery procedure.
5. Determine the last complete event accepted by PL using the active session and `LAST_ACCEPTED` context.
6. If the event boundary is uncertain, invalidate the book and reconstruct from a trusted point.
7. Reuse/release the source buffer only after DMA ownership has safely ended.

The detailed reset register sequence belongs to the selected AXI DMA IP/driver documentation and is not duplicated in this project ABI.

# 10. Software API Boundary

The ARM code should access the hardware through these software services rather than scattering raw register reads/writes across the application:

| Service/API responsibility | Main operations |
|---|---|
| `accelerator_probe()` | Read device/ABI/capability and reject incompatible hardware |
| `accelerator_configure()` | Validate and stage mode/session/pool settings; apply and verify readback |
| `accelerator_initialize()` | Request PL initialization and wait with timeout/error handling |
| `accelerator_quiesce()` | Stop new frame acceptance and wait for `QUIESCED` |
| `accelerator_wait_drained()` | Wait for `DRAINED` and verify MM2S/accounting side conditions |
| `accelerator_resume()` | Enable PL acceptance after all source/epoch prerequisites are met |
| `accelerator_invalidate_book()` | Request PL-owned `BOOK_VALID` clearing |
| `accelerator_snapshot()` | Capture, read, validate and release a coherent status snapshot |
| `dma_submit_mm2s()` | Submit a contiguous batch of 64-byte event slots through the DMA driver |
| `dma_reap_mm2s()` | Process completion/error and release DMA buffer ownership |
| Optional future S2MM status-export service | Not part of the initial six-operation book-only baseline |

All waits require bounded timeouts. Timeout values are platform/performance configuration, not hard-coded into this interface specification. A timeout must trigger diagnostic capture and a defined recovery path, not an infinite busy loop.

# 11. Verification Requirements

The interface must be verified at unit, integration and board levels.

| Test group | Required tests |
|---|---|
| Register access | Read identity/version/capabilities; reserved bits read zero; invalid ABI rejected |
| Configuration | Aligned/unaligned bases, supported/unsupported capacities, overlap detection, invalid mode, apply only while quiesced/drained |
| Command semantics | W1P pulse, illegal command state, command serialization, init success/failure, quiesce and resume |
| Quiesce/drain | Quiesce during idle, during a partial two-beat frame, while events are in flight, with outstanding AXI responses, and with outstanding AXI transactions |
| Event slot adapter | One slot, multiple slots, batch boundaries, bad length, non-zero five-byte padding, malformed 59-byte canonical padding |
| AXI4-Stream | Correct two beats/event, `TKEEP`, per-event `TLAST`, lane order, backpressure stability |
| DMA ownership | CPU flush before MM2S, no CPU write while DMA-owned, completion/error ownership transitions, safe reuse after reset |
| Cache coherency | Patterns exposing stale cache lines for MM2S, alignment and cache-line boundary cases; add S2MM cache tests only if that optional path is approved |
| Progress | Accepted/published/retired separation, filtered feed-sequence gaps, 64-bit feed-sequence reads, event-tag wrap/epoch rotation |
| Snapshot | Atomic multiword values, stable bank while read, release/capture race, snapshot ID increment, capture failure |
| Interrupts | Each source, mask/unmask, sticky status, W1C acknowledgement, simultaneous sources, DMA IRQ separation |
| Error capture | First-error retention, diagnostic completeness, acknowledgement, counters continue, clear does not restore validity |
| Recovery | Feed gap, MM2S partial failure, PL fault, stale event/session, reset with outstanding transactions |
| Optional future S2MM status export | Only if separately approved: framing, buffer ownership, cache invalidation, status identity and overflow handling; not required for the initial book-only baseline |

The SystemVerilog testbench and ARM software must share golden test vectors for the canonical event image and the 64-byte slot adapter. Every implementation-defined register field and error code must be declared in a shared versioned interface header/package.

The detailed register/command/snapshot/interrupt tests in this section are mapped to the `IF-*` test IDs in `../verification/verification_plan.md` v0.21. The ABI remains proposed until those tests pass against the instantiated RTL and actual Vivado address map.

# 12. Open Decisions and Freeze Criteria

Identifier IF-09 is intentionally unassigned in the current interface decision register. The next newly assigned item is IF-10; historical identifiers are not renumbered.

| ID | Open item | Required resolution |
|---|---|---|
| IF-01 | Absolute PS address segments for accelerator and AXI DMA | Assign in Vivado and reflect in BSP/device tree |
| IF-02 | Exact PL AXI4-Lite address width and clock/reset wiring | Freeze in block design and CDC/reset review |
| IF-03 | Exact identity, ABI and hardware-version constant values | Define in RTL package and software header |
| IF-04 | Exact numeric error-code/source encodings | Freeze in shared RTL/software definitions |
| IF-05 | Physical HP port selection and SmartConnect/width-converter topology | Vivado integration and bandwidth/latency measurement |
| IF-06 | AXI DMA memory/stream width, address width, DRE, burst and maximum-length settings | Confirm selected IP configuration and generated driver metadata |
| IF-07 | Exact DMA driver APIs and transfer completion semantics | Select bare-metal BSP/library; verify against hardware |
| IF-08 | Whether a bulk S2MM status-export capability is added in a future revision | Not part of the initial baseline; only decide after a separately approved use case, record ABI, buffering and overflow policy |
| IF-10 | Snapshot capture latency and whether all summary/counter registers are implemented in first RTL | Freeze during RTL microarchitecture and verify atomicity |
| IF-11 | Event-tag reset value and stream-session rotation procedure | Implement and verify epoch boundary before wrap |
| IF-12 | Exact clock-domain crossings for AXI4-Lite, event stream, record master and interrupts | Freeze with clock/reset architecture |
| IF-13 | Performance counter set and clear/saturation policy | Agree in verification/performance design |
| IF-14 | DMA termination/partial-transfer recovery sequence | Follow exact selected DMA IP/driver and test at every stream boundary |
| IF-15 | Best bid/ask/depth summary register implementation and empty-state encoding | Freeze with analytics/status implementation |
| IF-16 | `SPREAD` signedness, crossed-book representation and overflow behaviour | Define representation for uncrossed/crossed books and the full unsigned-price difference range before software relies on `0x1DC` |

This document proposes an ABI map to guide implementation; it does not imply every listed register has been instantiated. The map becomes frozen only after the RTL register package, Vivado address map, BSP access layer and directed register tests agree.

# 13. Implementation Sequence

1. Implement the AXI4-Lite identity/version/capability and safe status registers.
2. Implement configuration registers and validate DDR base/capacity constraints.
3. Implement command/status handshake for apply-config, initialize, quiesce, drain, resume and invalidation.
4. Verify PS reads/writes and timeouts with bare-metal software.
5. Integrate AXI DMA separately and complete an MM2S known-pattern smoke test.
6. Implement the 64-byte slot staging adapter and verify canonical 2-beat framing with backpressure.
7. Implement the snapshot bank and progress watermark capture.
8. Add PL/DMA interrupt handling after polling-based bring-up is stable.
9. Add S2MM report handling only when a report ABI and use case are finalized.
10. Add cache-coherency, reset, fault and partial-transfer integration tests.

# References and Related Documents

The cross-layer test IDs and milestone acceptance criteria are defined in `../verification/verification_plan.md` v0.21.

1. `system_requirements.md` v0.11 — system requirements, operating modes, validity, reset/recovery and observability.
2. `market_data_protocol.md` v1.3 — ITCH/MoldUDP64 semantics and the normalized-event serialization/AXI4-Stream contract.
3. `hardware_architecture.md` v0.10 — Zynq PS/PL topology, DDR3, AXI DMA, record-memory master, clocks and resets.
4. `software_architecture.md` v0.6 — ARM software components, execution model, feed processing, DMA manager and recovery coordinator.
5. `data_flow.md` v0.7 — end-to-end data movement, progress, validity, reset and recovery lifecycle.
6. `order_book_design.md` v0.7 — event tracking, publication/retirement, forwarding and PL state invariants.

---
