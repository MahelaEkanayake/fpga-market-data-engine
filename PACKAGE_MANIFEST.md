# Documentation Package Manifest

**Generated:** 9 December 2026  
**Package:** `market_data_fpga_engine_v0_5`  
**Status:** Coordinated architecture and verification-plan baseline; implementation and verification execution remain pending unless explicitly evidenced.

## Documents included

- `README.md` — project overview, status, roadmap and documentation authority map.
- `PACKAGE_MANIFEST.md` — package inventory, structure and validation summary.
- `docs/README.md` — engineering documentation index and authority map.
- `docs/requirements/system_requirements.md` — v0.7.
- `docs/protocol/market_data_protocol.md` — v1.0.
- `docs/architecture/hardware_architecture.md` — v0.7.
- `docs/architecture/software_architecture.md` — v0.3.
- `docs/architecture/data_flow.md` — v0.4.
- `docs/architecture/order_book_design.md` — v0.4.
- `docs/architecture/arm_fpga_interface.md` — v0.2 proposed software/RTL ABI baseline.
- `docs/verification/verification_plan.md` — v0.1 initial cross-layer verification strategy.

A future `performance_report.md` remains planned; this package defines performance measurement methods but contains no claimed measured results.

## Root-level diagram set

Eighteen diagrams are stored directly in the repository-root `diagrams/` directory. Every diagram is supplied as an SVG rendering and an editable Graphviz `.dot` source. The catalogue is `diagrams/README.md`. There is no nested diagram directory under `docs/`.

Diagrams 01–11 use the user's supplied Graphviz sources as the design baseline, retaining the corrected Stock Locate directory behaviour. Diagrams 12–15 cover PS–PL interface topology, DMA buffer ownership, control lifecycle and coherent snapshots. Diagrams 16–18 cover verification hierarchy, test environments/shared vectors and test traceability.

The diagram set distinguishes:
- PC TCP functional-test upload from live UDP multicast.
- Feed-wide MoldUDP64 sequencing before selected-instrument filtering.
- Stock Locate directory updates from instrument-specific message routing.
- Logical payload, canonical image, staging slot, AXI4-Stream frame and DMA batch.
- AXI DMA from the dedicated PL record-memory master.
- DMA memory-side width conversion to the proposed HP path.
- Complete-event admission, ordered publication and ordered retirement.
- Source-validity ownership, book validity and trade-statistics validity.
- Accelerator AXI4-Lite control from AXI DMA control.
- Verification levels and the distinction between planned tests and recorded evidence.

## File structure

```text
market_data_fpga_engine_v0_5/
├── README.md
├── PACKAGE_MANIFEST.md
├── diagrams/                         # root-level diagrams, SVG + editable DOT
│   ├── README.md
│   ├── 01_system_context.dot/.svg
│   ├── ...
│   └── 18_test_traceability.dot/.svg
└── docs/
    ├── README.md
    ├── requirements/system_requirements.md
    ├── protocol/market_data_protocol.md
    ├── architecture/
    │   ├── hardware_architecture.md
    │   ├── software_architecture.md
    │   ├── data_flow.md
    │   ├── order_book_design.md
    │   ├── arm_fpga_interface.md
    │   └── decisions/README.md
    └── verification/verification_plan.md
```

## Engineering status and limitations

The documents describe a design and verification-plan baseline. They do not claim the ARM software, RTL, Vivado block design, testbenches, recovery service or performance targets have been implemented or verified. Proposed register offsets, DMA configuration, clock/IRQ wiring, report ABI, full-book observation path and platform-specific test tools remain open where identified.

## Package validation

- All Graphviz sources are rendered to SVG.
- SVG files are checked for well-formed XML.
- Local Markdown links are checked against the assembled package.
- Archive integrity is checked after ZIP creation.
