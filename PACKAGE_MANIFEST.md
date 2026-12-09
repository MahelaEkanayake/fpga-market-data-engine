# Documentation Package Manifest

**Generated:** 9 December 2026  
**Package:** `market_data_fpga_engine_v0_4`  
**Status:** Coordinated architecture/documentation baseline; implementation and verification remain pending where identified by the documents.

## Documents included

- `README.md` — project overview, status, roadmap and authority map.
- `PACKAGE_MANIFEST.md` — this package inventory.
- `docs/README.md` — engineering documentation index, file structure and document authority map.
- `docs/requirements/system_requirements.md` — v0.6.
- `docs/protocol/market_data_protocol.md` — v0.9.
- `docs/architecture/hardware_architecture.md` — v0.6.
- `docs/architecture/software_architecture.md` — v0.2.
- `docs/architecture/data_flow.md` — v0.3.
- `docs/architecture/order_book_design.md` — v0.3.
- `docs/architecture/arm_fpga_interface.md` — v0.1 proposed software/RTL ABI baseline.

Verification and performance report documents remain planned and are not included as completed specifications.

## Root-level diagram set

Fifteen architecture diagrams are stored directly in the repository-root `diagrams/` directory. Every diagram has an SVG rendering and an editable Graphviz `.dot` source. The catalogue is `diagrams/README.md`. There is no nested `docs/architecture/diagrams/` directory.

The supplied DOT sources for diagrams 01–11 in the latest user upload were used as the source baseline. Diagrams 12–15 are carried forward from the ARM–FPGA interface design package. Diagrams 02, 10 and 11 were refined to show the Stock Locate directory accurately as state updated by ITCH `R` directory messages, while instrument-scoped messages route separately to the selected-instrument filter and consult that mapping. All 15 SVGs were freshly rendered from their DOT sources and checked for well-formed XML.

The diagram set distinguishes:
- PC TCP functional-test upload from live UDP multicast.
- Feed-wide MoldUDP64 sequencing before selected-instrument filtering.
- The 465-bit logical payload, 59-byte canonical image, proposed 64-byte staging slot, AXI4-Stream event frame and DMA batch.
- AXI DMA memory-width requirements and the proposed conversion to the Zynq HP path.
- AXI DMA and the dedicated PL record-memory master as separate PL-side memory masters.
- Complete-frame admission, ordered publication and ordered retirement.
- TCP backpressure, UDP recovery buffering and PL AXI4-Stream backpressure.
- Separate ownership of source validity, displayed-book validity and trade-statistics validity.
- Accelerator AXI4-Lite registers separated from AXI DMA control registers.
- `QUIESCED` distinguished from `DRAINED`, and DMA completion distinguished from FPGA retirement.

## File structure

```text
market_data_fpga_engine_v0_4/
├── README.md
├── PACKAGE_MANIFEST.md
├── diagrams/
│   ├── README.md
│   ├── 01_system_context.dot / .svg
│   ├── ...
│   └── 15_status_snapshot.dot / .svg
└── docs/
    ├── README.md
    ├── requirements/system_requirements.md
    ├── protocol/market_data_protocol.md
    └── architecture/
        ├── hardware_architecture.md
        ├── software_architecture.md
        ├── data_flow.md
        ├── order_book_design.md
        ├── arm_fpga_interface.md
        └── decisions/README.md
```

## Engineering status and limitations

The documents describe a design baseline. They do not claim the ARM software, RTL, Vivado block design, recovery service or performance targets have been implemented or verified. Relative register offsets and handshake semantics in the interface specification are proposals; absolute PS address segments, IP customization, clock/IRQ routing, final report ABI and board-level integration remain open where stated.
