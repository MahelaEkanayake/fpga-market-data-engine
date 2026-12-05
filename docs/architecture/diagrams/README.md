# Architecture Diagrams

These diagrams are conceptual design views. They are not Vivado block-design exports or implementation-verified netlists. Graphviz `.dot` sources are included alongside SVG renderings so the diagrams can be edited and regenerated.

| ID | Diagram | Primary document |
|---|---|---|
| 01 | [System context and processing modes](01_system_context.svg) ([source](01_system_context.dot)) | Project README / System Requirements |
| 02 | [End-to-end data flow](02_data_flow.svg) ([source](02_data_flow.dot)) | Data Flow Design |
| 03 | [PS–PL hardware and memory architecture](03_ps_pl_hardware.svg) ([source](03_ps_pl_hardware.dot)) | Hardware Architecture |
| 04 | [Normalized event serialization and AXI4-Stream framing](04_event_frame.svg) ([source](04_event_frame.dot)) | Market Data Protocol |
| 05 | [Order-book data structures](05_orderbook_structures.svg) ([source](05_orderbook_structures.dot)) | Order Book Design |
| 06 | [Event processing pipeline and commit semantics](06_event_pipeline.svg) ([source](06_event_pipeline.dot)) | Data Flow Design / Order Book Design |
| 07 | [Backpressure and resource exhaustion](07_backpressure.svg) ([source](07_backpressure.dot)) | Data Flow Design |
| 08 | [Validity ownership and recovery](08_validity_recovery.svg) ([source](08_validity_recovery.dot)) | Data Flow Design / Market Data Protocol |
| 09 | [Platform startup and book initialization](09_startup_initialization.svg) ([source](09_startup_initialization.dot)) | Data Flow Design / Hardware Architecture |
