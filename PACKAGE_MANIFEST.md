# Documentation Package Manifest

**Generated:** 11 December 2026

**Package:** `market_data_fpga_engine_v0_5`  
**Status:** Coordinated documentation and verification baseline; Python serializer and protocol-reference suites passed in the packaged source snapshot; independent order-book reference model and hardware implementation/verification remain pending.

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
- `docs/verification/verification_plan.md` — v0.3 verification methodology and acceptance gates.
- `docs/verification/m0_progress_dashboard.md` — v1.0 M0 milestone status, evidence interpretation and next task.
- `verification/reports/m0_serializer_verification.md` — detailed GV/NT/PROT execution report.
- `verification/suite_registry.json` — machine-readable active/planned suite registry, including REF as NOT RUN until M0.3 is implemented.

- `docs/performance/performance_report.md` — performance measurement framework. Measured throughput, latency, timing-closure and FPGA resource results remain pending.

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
├── .gitignore
├── diagrams/                         # 18 root-level DOT/SVG diagram pairs
│   ├── README.md
│   ├── 01_system_context.dot/.svg
│   ├── ...
│   └── 18_test_traceability.dot/.svg
├── docs/
│   ├── README.md
│   ├── requirements/system_requirements.md
│   ├── protocol/market_data_protocol.md
│   ├── architecture/
│   ├── performance/performance_report.md
│   └── verification/
│       ├── verification_plan.md
│       └── m0_progress_dashboard.md
├── software/
│   ├── python/event_serializer.py
│   └── reference_engine/README.md
└── verification/
    ├── suite_registry.json
    ├── python/
    │   ├── run_m0_regression.py
    │   ├── golden_vector_tests/
    │   ├── negative_tests/
    │   └── protocol_tests/
    ├── vectors/
    │   ├── golden_vectors/
    │   ├── negative_test_vectors/
    │   └── protocol_test_vectors/
    └── reports/
        ├── evidence/
        └── m0_serializer_verification.md
```

## Verification document ownership

- `docs/verification/verification_plan.md` defines verification methods and acceptance criteria.
- `docs/verification/m0_progress_dashboard.md` owns M0 milestone status and the next task.
- `verification/reports/m0_serializer_verification.md` records detailed GV/NT/PROT results.
- `verification/suite_registry.json` identifies active and planned suites, including REF as NOT RUN until M0.3 is implemented.

## Engineering status and limitations

The documents describe a design and verification-plan baseline. The Python serializer and protocol-reference suites have passed in the packaged source snapshot; this does not demonstrate the independent order-book model, ARM runtime, RTL, Vivado block design, testbenches, DMA integration, recovery service or hardware performance. The archive does not contain `.git`, so the packaged verification run cannot be bound to the user's current commit; rerun the unified regression in the working Git repository to capture commit and dirty-tree provenance. Proposed register offsets, DMA configuration, clock/IRQ wiring, report ABI, full-book observation path and platform-specific test tools remain open where identified.

## Package validation

The updated source snapshot was validated with the following checks:

- Unified active Python regression: GV 7/7, NT 7/7 and PROT 8/8 passed (22 reported suite entries across mixed units); REF is explicitly registered as NOT RUN because M0.3 is not implemented.
- All 41 JSON test-vector files parse successfully.
- All 28 Python source files compile successfully.
- All 18 Graphviz DOT sources render successfully without Graphviz warnings; all 18 generated SVG files parse as XML and match fresh DOT renders.
- All 69 checked local Markdown links, including heading anchors, resolve within the package.
- Obsolete `scripts/...` and root `test_vectors/...` source-path references were not found.
- The M0 runner records suite status, Python environment, a scoped design/source/configuration/vector manifest hash, and Git provenance when run inside the user's repository. The packaged archive itself excludes `.git` and is not commit-bound.

These checks do not demonstrate RTL simulation, Vivado synthesis/implementation, timing closure, DMA integration or physical-board operation. The package regression is host-side Python evidence only.
