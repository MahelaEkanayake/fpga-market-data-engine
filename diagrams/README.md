# Corrected ARM-Controlled DMA Diagrams

This folder contains corrected versions of the three diagrams affected by the DMA-control clarification.

| Diagram | Description |
|---|---|
| `01_system_context` | Shows ARM software reaching both DMA control and accelerator control through the PS AXI GP master. |
| `03_ps_pl_hardware` | Shows the AXI DMA `S_AXI_LITE` control/status slave separately from the accelerator AXI4-Lite register bank. |
| `12_ps_pl_interface` | Shows the explicit ARM → PS AXI GP → DMA `S_AXI_LITE` configuration path, separate accelerator register path, and autonomous DMA data movement after start. |

Each diagram is supplied as editable Graphviz `.dot` source and rendered SVG.

## Interface interpretation

- ARM software configures, starts, stops and monitors the AXI DMA through its AXI4-Lite control/status interface, accessed by a PS AXI GP master.
- ARM software accesses the accelerator's AXI4-Lite control/status registers through a separate register interface.
- After a DMA channel is configured and started, AXI DMA hardware autonomously transfers data between DDR and AXI4-Stream.
- The DMA memory-mapped path and the dedicated PL record-memory master are separate PL-side memory masters.
- Exact AXI GP port selection, HP port allocation, interconnect topology and width conversion remain implementation items to confirm in Vivado.

These are logical architecture diagrams, not Vivado block-design exports or implementation evidence.
