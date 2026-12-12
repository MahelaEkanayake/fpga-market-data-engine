# Architecture Diagram Catalogue

The repository contains 18 architecture and verification diagrams. Each diagram is maintained as an editable Graphviz `.dot` source and a generated SVG rendering. The DOT source is authoritative; regenerate the SVG after editing the source.

## Catalogue

| ID | Diagram | Description | Primary concern |
|---|---|---|---|
| 01 | `01_system_context` | System boundary, external market-data source, ARM Processing System and FPGA Programmable Logic responsibilities. | System context and component boundaries |
| 02 | `02_data_flow` | End-to-end path from exchange feed reception through normalization, DDR staging, DMA, PL processing and reports. | Cross-component data flow |
| 03 | `03_ps_pl_hardware` | Zynq PS/PL hardware partition, DDR connectivity, AXI control and streaming interfaces. | Hardware topology |
| 04 | `04_event_frame` | 465-bit logical event, 59-byte canonical image, 64-byte slot and two-beat 256-bit AXI representation. | Event encoding and framing |
| 05 | `05_orderbook_structures` | Order records, price-level structures, queues/lists and lookup organization. | Order-book data structures |
| 06 | `06_event_pipeline` | Event admission, lookup, update, publication and retirement stages. | Processing pipeline |
| 07 | `07_backpressure` | Input stalls, queue pressure, capacity conditions and flow-control behaviour. | Backpressure and admission control |
| 08 | `08_validity_recovery` | Source validity, book validity, fault handling, recovery and reconstruction boundaries. | Validity and recovery |
| 09 | `09_startup_initialization` | Boot readiness, PL initialization, input-source selection and starting-state synchronization. | Startup and initialization |
| 10 | `10_software_architecture` | ARM-side software modules and responsibilities. | Software architecture |
| 11 | `11_feed_sequence` | MoldUDP64 sequencing, gap detection, recovery and selected-instrument filtering. | Feed continuity and sequencing |
| 12 | `12_ps_pl_interface` | Explicit ARM-controlled AXI DMA, accelerator control registers, stream adapter and PL record-memory path. | PS–PL interface topology |
| 13 | `13_dma_buffer_ownership` | ARM/DMA buffer ownership transitions alongside independent PL event progress. | DMA buffer ownership and event progress |
| 14 | `14_control_lifecycle` | Reset, configuration, initialization, run, quiesce, drain and fault states. | Accelerator lifecycle |
| 15 | `15_status_snapshot` | Coherent status capture, progress identity, interrupt notification and snapshot release. | Status and progress reporting |
| 16 | `16_verification_strategy` | Verification levels from contract and Python reference checks through RTL, subsystem and board validation. | Verification hierarchy |
| 17 | `17_verification_environment` | Test environments, shared vectors, Python reference models and hardware verification components. | Verification environment |
| 18 | `18_test_traceability` | Traceability between requirements, design elements, test identifiers and recorded evidence. | Requirements/test traceability |

## Regeneration

Run from the repository root:

```bash
for source in diagrams/*.dot; do
    dot -Tsvg "$source" -o "${source%.dot}.svg"
done
```

Validate all sources and renderings:

```bash
for source in diagrams/*.dot; do dot -Tsvg "$source" -o /tmp/"$(basename "${source%.dot}")".svg || exit 1; done
for drawing in diagrams/*.svg; do xmllint --noout "$drawing" || exit 1; done
```

For diagrams using orthogonal splines, edge annotations use Graphviz `xlabel` where required to avoid unsupported edge-label placement warnings. Inspect generated SVG output after any layout-affecting change.

## ARM-controlled DMA clarification

The PS AXI GP master provides the ARM software's memory-mapped access to both the AXI DMA control/status interface and the accelerator's separate AXI4-Lite register bank. DMA is configured and started through its `S_AXI_LITE` interface; after start, the DMA hardware autonomously moves data between DDR and AXI4-Stream. These logical control/data boundaries are shown in diagrams 01, 03 and 12. They are not Vivado block-design exports or implementation evidence.
