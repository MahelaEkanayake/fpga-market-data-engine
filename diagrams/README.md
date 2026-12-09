# Architecture Diagrams

This folder contains 18 logical engineering diagrams. Each diagram is supplied as an SVG rendering and an editable Graphviz `.dot` source. These are logical design views, not Vivado block-design exports, timing diagrams, verified netlists, or proof of implementation. The associated design documents remain authoritative.

## Arrow legend used in every diagram

Each diagram includes the same arrow legend:

| Arrow appearance | Meaning |
|---|---|
| **Solid arrow** | Primary data flow, functional flow, or physical/interface connection. |
| **Dashed arrow** | Control, status, coordination, dependency, or a proposed/optional path. Read the edge label for the specific meaning. |
| **Dotted arrow** | Notification, reference, or annotation relationship. Read the edge label for the specific meaning. |

Arrowheads indicate direction. Edges with arrowheads at both ends represent bidirectional access or transfer. Edges without arrowheads are annotation connectors rather than directional transfers. Edge labels are authoritative for the exact signal, transaction, or information being represented.

## Diagram catalogue

| ID | Diagram | Primary document |
|---|---|---|
| 01 | [System context and operating modes](01_system_context.svg) ([DOT source](01_system_context.dot)) | System Requirements |
| 02 | [End-to-end data flow](02_data_flow.svg) ([DOT source](02_data_flow.dot)) | Data Flow |
| 03 | [PS–PL hardware and DDR3 connectivity](03_ps_pl_hardware.svg) ([DOT source](03_ps_pl_hardware.dot)) | Hardware Architecture |
| 04 | [Normalized event serialization and AXI4-Stream framing](04_event_frame.svg) ([DOT source](04_event_frame.dot)) | Market Data Protocol |
| 05 | [Order-book data structures](05_orderbook_structures.svg) ([DOT source](05_orderbook_structures.dot)) | Order Book Design |
| 06 | [PL event pipeline and commit ordering](06_event_pipeline.svg) ([DOT source](06_event_pipeline.dot)) | Data Flow / Order Book Design |
| 07 | [Backpressure and resource exhaustion](07_backpressure.svg) ([DOT source](07_backpressure.dot)) | Data Flow |
| 08 | [Validity ownership and coordinated recovery](08_validity_recovery.svg) ([DOT source](08_validity_recovery.dot)) | Data Flow / Software Architecture |
| 09 | [Startup and initialization](09_startup_initialization.svg) ([DOT source](09_startup_initialization.dot)) | Data Flow / Hardware Architecture |
| 10 | [ARM PS software architecture](10_software_architecture.svg) ([DOT source](10_software_architecture.dot)) | Software Architecture |
| 11 | [Live-feed sequence processing before instrument filtering](11_feed_sequence.svg) ([DOT source](11_feed_sequence.dot)) | Market Data Protocol / Software Architecture |
| 12 | [PS–PL interface topology](12_ps_pl_interface.svg) ([DOT source](12_ps_pl_interface.dot)) | ARM–FPGA Interface / Hardware Architecture |
| 13 | [DMA buffer ownership lifecycle](13_dma_buffer_ownership.svg) ([DOT source](13_dma_buffer_ownership.dot)) | ARM–FPGA Interface / Software Architecture |
| 14 | [Accelerator control lifecycle](14_control_lifecycle.svg) ([DOT source](14_control_lifecycle.dot)) | ARM–FPGA Interface / Data Flow |
| 15 | [Coherent status snapshot and progress reporting](15_status_snapshot.svg) ([DOT source](15_status_snapshot.dot)) | ARM–FPGA Interface |
| 16 | [Verification strategy — levels and evidence flow](16_verification_strategy.svg) ([DOT source](16_verification_strategy.dot)) | Verification Plan |
| 17 | [Verification environments and shared test artifacts](17_verification_environment.svg) ([DOT source](17_verification_environment.dot)) | Verification Plan / Software Architecture |
| 18 | [Test traceability — design concerns, suites and evidence](18_test_traceability.svg) ([DOT source](18_test_traceability.dot)) | Verification Plan / System Requirements |

## Diagram accuracy rules

- The PC TCP upload is a development/test input. It is not the live market-data protocol.
- Live feed processing uses UDP multicast, MoldUDP64 sequencing, and ITCH parsing on the ARM PS.
- Feed-wide sequencing occurs before selected-instrument filtering.
- ITCH `R` directory messages update the current-day Stock Locate mapping; instrument-scoped messages are routed separately to the selected-instrument filter, which consults that mapping.
- The 465-bit logical payload, 59-byte canonical image, proposed 64-byte staging slot, and DMA batch are distinct representations/boundaries.
- The 256-bit AXI4-Stream event frame uses two beats per event. A stream adapter establishes per-event `TKEEP` and `TLAST` when staging slots are transferred in batches.
- The AXI DMA path and dedicated PL record-memory master are separate PL-side masters. They share DDR-controller bandwidth; their final HP/interconnect topology is not frozen.
- `FEED_VALID`, `TEST_SOURCE_VALID`, `BOOK_VALID`, and `TRADE_STATS_VALID` have separate meanings and owners.
- Event work may overlap internally, but complete publication and retirement remain in acceptance order.
- Accelerator AXI4-Lite control/status registers and AXI DMA control registers are separate software-visible interfaces.
- `QUIESCED` (ingress stopped) and `DRAINED` (accepted work and required transactions/reports accounted for) are distinct lifecycle conditions.
- DMA source-buffer ownership returns to the CPU after DMA has finished reading the buffer; that is not proof of FPGA event retirement.
- Any parameter marked proposed or provisional remains labelled that way until implementation and verification evidence exists.

## Verification diagram conventions

The verification diagrams show planned test environments and evidence flow. They are not proof that simulation, board tests, coverage closure, or performance measurements have occurred. Test status and pass criteria are defined in `docs/verification/verification_plan.md`.
