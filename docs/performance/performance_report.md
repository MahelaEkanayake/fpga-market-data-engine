# Performance Measurement Report

- **Project:** FPGA-Accelerated Real-Time Financial Market Data Processing Engine
- **Document:** `performance_report.md`
- **Version:** 0.1
- **Status:** Measurement framework established; hardware measurements not yet available
- **Target platform:** Digilent Arty Z7-20 / Zynq-7020 (`XC7Z020-1CLG400C`)
- **Baseline date:** 11 December 2026
- **Authority:** This document is the repository authority for measured throughput, latency, timing, resource and memory-traffic results.

---

## 1. Purpose and status

This report defines how performance results will be measured and recorded for the FPGA market-data engine. It separates provisional project targets from measured implementation results.

**No throughput, latency, clock-frequency, timing-closure, DDR-bandwidth or FPGA-resource result is currently claimed as achieved by this report.** The tables below are templates until populated from an identified Vivado build, test run and hardware configuration.

The system-level performance objectives are owned by `../requirements/system_requirements.md` §8. This report owns the measurement method and the recorded result evidence. The verification procedure and acceptance gates are owned by `../verification/verification_plan.md`.

## 2. Provisional objectives (not measured results)

The following values are copied from the current System Requirements v0.10 baseline. They are targets, not current performance claims.

| Parameter | Initial target | Stretch target | Status |
|---|---:|---:|---|
| Sustained event throughput | 1,000,000 events/s | 10,000,000 events/s | Provisional target; not measured |
| Simultaneously active orders | 1,024 | 4,096 | Stretch requires capacity redesign/re-evaluation |
| Simultaneously active price levels | 1,024 | Re-evaluate | Provisional capacity |
| PL clock frequency | 100 MHz | 200 MHz | Subject to implementation and timing closure |
| Processing latency | Measure and characterize | Optimize and characterize | No numeric limit specified |

## 3. Measurement definitions and boundaries

### 3.1 Sustained event throughput

Report the number of valid normalized events retired by the FPGA per measurement interval. Use the documented `LAST_RETIRED`/retirement accounting boundary where implemented; do not substitute DMA completion or ingress acceptance for completed event processing.

`Throughput (events/s) = retired valid events / measurement interval (seconds)`

Record warm-up policy, measurement duration, event mix, book occupancy, backpressure, input rate and whether host/PS transfer overhead is included. Report accelerator-only and end-to-end throughput separately when both are available.

### 3.2 Processing latency

The primary accelerator latency boundary is event acceptance at the defined hardware ingress interface through committed order-book update/completion availability, consistent with System Requirements v0.10 §8.2. Record the exact signal/counter or simulation timestamps used to establish both endpoints.

Report mean, median, p95, p99, p99.9 and maximum observed latency when sample size supports those statistics. Do not call the maximum observed value a worst-case bound. Measure host-to-FPGA end-to-end latency separately and state its boundaries.

### 3.3 Initiation interval and pipeline behaviour

Record the number of clock cycles between successive accepted events under the stated workload. Distinguish nominal initiation interval from observed throughput under memory stalls, dependencies and backpressure. Include the achieved clock frequency when converting cycles to time.

### 3.4 Clock and timing closure

Record the requested clock, achieved implementation frequency, worst negative slack (WNS), total negative slack (TNS), hold slack and the relevant Vivado timing summary. Identify the clock domain and constraints used. A requested clock is not an achieved clock.

### 3.5 FPGA resource utilization

Capture the Vivado utilization report for the exact implemented design. At minimum record LUT, LUTRAM, flip-flop, BRAM tile/36-Kb equivalent and DSP utilization, plus device totals and percentages. Include whether values are post-synthesis or post-implementation. Do not mix those stages in one comparison.

### 3.6 DDR and AXI traffic

Record read/write transaction counts, bytes transferred, burst lengths, outstanding transaction levels, observed bandwidth, backpressure/stall cycles and relevant HP/interconnect configuration. Keep the event MM2S path distinct from the PL record-memory master and any later S2MM report path. State whether the value is measured at a counter, derived from transactions or estimated.

## 4. Workload and experimental controls

Every benchmark must record the following controls:

| Control | Required record |
|---|---|
| Source revision | Git commit, working-tree state and source-diff hash if dirty |
| Hardware | Board revision and FPGA part |
| Toolchain | Vivado version, IP versions and build/run identifiers |
| Clocks/resets | Clock frequencies, constraints and reset configuration |
| Event workload | Event mix, sequence length, vector/input hash and random seed |
| Book state | Active orders, active price levels and occupancy distribution |
| Traffic | Input rate, batch size, transfer mode and backpressure conditions |
| Measurement boundary | Exact start/end events, signals or counters |
| Run conditions | Warm-up, steady-state window, repetitions and environmental notes |
| Evidence | Raw logs, reports, waveforms/counter dumps and SHA-256 hashes |

Use repeatable workloads for comparisons. Include at least a representative mixed-event workload and stress workloads that exercise high occupancy, hash-chain growth, memory dependencies and ingress backpressure when those behaviours are implemented.

## 5. Results dashboard

No measured result is populated in this baseline. Replace `Not measured` only when a reproducible result and its evidence are available.

| Metric | Target/reference | Measured result | Build/run ID | Evidence | Status |
|---|---|---|---|---|---|
| Sustained throughput | 1 M events/s initial | Not measured | — | — | Pending |
| Stretch throughput | 10 M events/s | Not measured | — | — | Pending |
| Accelerator latency | Characterize | Not measured | — | — | Pending |
| End-to-end latency | Characterize separately | Not measured | — | — | Pending |
| Initiation interval | Characterize | Not measured | — | — | Pending |
| Achieved PL clock | 100 MHz initial target | Not measured | — | — | Pending |
| Timing closure | Positive required slack at target clocks | Not measured | — | — | Pending |
| LUT utilization | Device/report dependent | Not measured | — | — | Pending |
| Flip-flop utilization | Device/report dependent | Not measured | — | — | Pending |
| BRAM utilization | Device/report dependent | Not measured | — | — | Pending |
| DSP utilization | Device/report dependent | Not measured | — | — | Pending |
| DDR read/write bandwidth | Characterize | Not measured | — | — | Pending |

## 6. Per-run record template

Copy this subsection for each measured build/run. Do not combine results from different source revisions or Vivado implementation stages without clearly separating them.

- **Run ID:**
- **Date/time (UTC):**
- **Git commit:**
- **Working tree:** clean / dirty (include diff hash when dirty)
- **Board / FPGA part:**
- **Vivado and IP versions:**
- **Build/run directory:**
- **Clock and constraints:**
- **Workload and input hash:**
- **Book occupancy:**
- **Measurement boundary:**
- **Warm-up / measurement duration / repetitions:**
- **Throughput:**
- **Latency distribution:**
- **Initiation interval:**
- **Timing results:**
- **Resource results:**
- **DDR/AXI traffic:**
- **Evidence paths and SHA-256:**
- **Limitations / interpretation:**

## 7. Reporting rules

1. Never present a target, simulation estimate or synthesis estimate as an on-board measured result.
2. State whether a result is from Python, RTL simulation, post-synthesis, post-implementation or physical-board execution.
3. Keep accelerator-only and end-to-end measurements separate.
4. State the workload and measurement boundaries beside every reported number.
5. Preserve failed and inconclusive runs; do not report only the best run without explaining the selection method.
6. Update this report when a new measured result is accepted, and retain enough raw evidence to reproduce it.

---

**Current status:** Measurement framework only. No hardware performance result has been measured or accepted.
