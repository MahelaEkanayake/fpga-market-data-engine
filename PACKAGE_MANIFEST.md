# Documentation Package Manifest

**Generated:** 7 December 2026  
**Package status:** Coordinated architecture/documentation baseline; implementation and verification remain pending where identified by the documents.

## Documents included

- `README.md` — project overview and navigation.
- `docs/README.md` — engineering documentation index and authority map.
- `docs/requirements/system_requirements.md` — v0.5.
- `docs/protocol/market_data_protocol.md` — v0.8.
- `docs/architecture/hardware_architecture.md` — v0.5.
- `docs/architecture/software_architecture.md` — v0.1.
- `docs/architecture/data_flow.md` — v0.2.
- `docs/architecture/order_book_design.md` — v0.2 (existing detailed PL design baseline, aligned to the updated system documents).
- Verification and performance report documents remain planned and are not included in this package.

## Diagram set

Eleven architecture diagrams are included under `docs/architecture/diagrams/`. Every diagram is supplied as an SVG rendering plus an editable Graphviz `.dot` source.

The updated diagrams explicitly distinguish:
- PC TCP functional-test upload from live UDP multicast.
- ARM feed-wide MoldUDP64 sequencing from selected-instrument filtering.
- The 465-bit event payload, 59-byte canonical image, proposed 64-byte staging slot and DMA batch boundaries.
- The AXI DMA 256-bit stream versus memory-mapped width constraint, and the proposed width-conversion stage to the 64-bit PS HP path.
- AXI DMA traffic from the dedicated PL record-memory master.
- Complete-event admission, ordered publication and ordered retirement.
- TCP flow control, UDP receive/recovery buffering and PL `TREADY` backpressure.
- Independent ownership of source validity, book validity and trade-statistics validity.
- Phase 1 bare-metal proposal from the still-open live-feed runtime choice.

## Engineering status

The documents describe a design baseline. They do not claim the ARM software, RTL, Vivado block design, recovery service or performance targets have been implemented or verified. Open implementation dependencies are retained in the documents.
