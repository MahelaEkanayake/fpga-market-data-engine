# M0 Progress Dashboard

**Project:** FPGA-Accelerated Real-Time Financial Market-Data Processing Engine  
**Target:** Digilent Arty Z7-20 / Zynq-7020 (`XC7Z020-1CLG400C`)
**Status date:** 14 December 2026
**Authority:** `verification_plan.md` defines acceptance criteria; this dashboard summarizes current implementation and execution evidence.

## 1. Overall status

**M0 remains OPEN.** The host-side Python foundation now includes four active suites: GV, NT, PROT and REF. The reference engine is implemented and has passed its initial directed test suite. These results do not establish RTL, AXI, DMA, Zynq integration or physical-board correctness.

M0.1 contract review is accepted at the host-side specification/Python level; M0.2 remains open for separate tool/fixture acceptance. PROT-013 now validates 89 PROT normalized-event instances and all seven NT negative inputs against the JSON Schema, with fixture-discovery guards. M0.3 has a working core model but does not yet satisfy the complete REF acceptance catalogue. M0.4 is planned. M0.5 has a registry-driven four-suite regression runner and evidence capture; its final acceptance review remains open.

## 2. Milestone status

| Milestone | Status | Evidence currently available | Remaining work |
|---|---|---|---|
| **M0.1 — Golden-vector specification** | **Passed — contract accepted** | 465-bit logical event, 59-byte canonical image, six-operation capability, Draft 2020-12 JSON Schema and eight valid examples across six operations are documented; GV and PROT-001/002 checks exist | PROT-011 checks 30 event-specific invalid combinations across all six operations; PROT-008 now exercises the configured OrderBook session API; PROT-012 covers metadata minima/maxima, invalid boundaries, filtered sequence gaps and canonical field extraction; PROT-013 validates 89 PROT instances plus all seven NT negative inputs; eight PROT-001 examples pass schema/oracle/serializer; Protocol §9.3 field map and six-operation rules reviewed |
| **M0.2 — Python event/protocol tools** | **Core operational — acceptance open** | Serializer, negative-input checks and Python protocol/reference checks; GV, NT and PROT suites are registered and executable | Review deterministic fixture/version conventions; serializer semantic gate and PROT-009/010/011 coverage now exist, including 30 event-specific rejects; generation/re-run audit remains open |
| **M0.3 — Independent Python order-book model** | **Core implemented — acceptance open** | Contract and architecture documentation; independent order dictionary + `(side, price)` FIFO-level model; six displayed-book operations; invariant checks; 57 directed tests passed | Map tests to every `REF-001`–`REF-015` minimum stimulus; add versioned JSON semantic vectors; add seeded randomized sequences and saved replay inputs |
| **M0.4 — Shared C/SystemVerilog definitions** | **Planned** | Protocol and software/RTL interface documents provide the source contracts | Add shared event constants/field definitions and automated C/SystemVerilog consistency checks |
| **M0.5 — Automated verification infrastructure** | **Core implemented — acceptance review open** | JSON suite registry; unified runner for GV/NT/PROT/REF; per-suite timeout; PASS/FAIL/BLOCKED/NOT RUN handling; child evidence preservation; logs, source manifest and Git provenance | Validate clean commit-bound repeatability and report stability; document controlled partial runs and evidence review procedure |

## 2.1 M0.1 field traceability

The consolidated six-operation event contract and field-to-test matrix are maintained in [`m0_1_event_traceability.md`](m0_1_event_traceability.md). PROT-011 adds 30 invalid cases and book no-mutation checks. PROT-008 calls the configured OrderBook session API; PROT-012 adds metadata endpoint/boundary and canonical field-extraction evidence. PROT-013 validates 89 PROT normalized-event instances plus all seven NT negative inputs, including missing-field/float/Boolean cases; M0.1 contract review is complete at the host-side specification/Python level.

## 3. Verification baseline and meaning

The latest recorded host-side results are:

| Suite | Reported unit | Result | Verification layer |
|---|---|---:|---|
| GV | Golden vectors | 7/7 passed | Python serializer |
| NT | Negative cases | 7/7 passed | Python input validation |
| PROT | Test scripts | 13/13 passed | Python protocol/reference checks |
| REF | Directed unit tests | 57/57 passed | Python order-book reference model |

These units are different and must not be added and described as a single assertion count. A passing suite proves only the checks implemented in that suite. In particular, PROT-004/006/007 are Python reference checks, not an RTL AXI adapter, DMA or hardware handshake result. REF tests the software oracle, not the FPGA design.

### Latest unified regression execution

<!-- UNIFIED_REGRESSION_RESULTS_START -->
Run timestamp (UTC): `2026-12-14T07:45:45+00:00`

**Active-suite result: PASSED**

| Suite | Result | Exit code |
|---|---|---:|
| GV | PASS | 0 |
| NT | PASS | 0 |
| PROT | PASS | 0 |
| REF | PASS | 0 |

Python: `3.13.5` (`/opt/pyvenv/bin/python3`)
Source/design/vector manifest SHA-256: `e8ef50af31d4680de586bfb31c15e8d96b38077f6b2fd90a00bbd9dd9573204c`
Git HEAD: `bb776affcd5712b3d8248fc4337f21212e89572a`; working tree before run: **clean**
Tracked diff SHA-256: `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`
Untracked content SHA-256: `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`
Combined log: `verification/reports/evidence/m0_regression.log`
Combined log SHA-256: `9f654b068585c78c956515199e2f988f9b906f321d7305a165b680bd13b21e89`

A partial `--only` run is explicitly reported as PARTIAL. A passing Python suite proves only its registered host-side scope; it does not establish RTL, DMA, integration or board-level correctness. The overall M0 milestone remains OPEN until M0.1–M0.5 acceptance criteria are met.
<!-- UNIFIED_REGRESSION_RESULTS_END -->

## 4. M0.3 reference-model scope

The Python reference engine models the displayed order book using software-native data structures. The initial supported book-changing operations are:

- `ADD`
- `EXECUTE`
- `EXECUTE_WITH_PRICE`
- `CANCEL`
- `DELETE`
- `REPLACE`

The tests cover book state, price levels, FIFO behaviour, best bid/ask, derived aggregates, invalid-event atomicity, event sequences and internal invariants. Normalized codes `0x07` and `0x08` are rejected as unsupported; this project does not implement trade statistics, a Match Number ledger, reversals or trade-contribution/S2MM reporting.

The current 57 passing tests are evidence of a working core, not proof that every minimum case in `REF-001`–`REF-015` is covered. The JSON vector directory is presently a specification placeholder; deterministic randomized replay is also outstanding.

## 5. Immediate development sequence

1. Close remaining M0.1/M0.2 items: executable JSON Schema validation, configured-session API coverage, metadata zero/max boundaries and clean-checkout repeatability.
2. Complete M0.3 coverage: map all `REF-*` requirements to executable tests, create reviewable JSON semantic vectors, and add seeded randomized sequences with saved inputs.
3. Implement M0.4 shared C/SystemVerilog definitions and consistency checks.
4. Complete M0.5 acceptance review using a clean Git checkout and reproducible four-suite evidence.
5. Proceed to RTL/interface verification only after the software contracts are sufficiently stable.

## 6. Hardware verification boundary

No RTL source, RTL testbench, synthesized design, timing-closure result, physical DMA transfer or Arty Z7-20 board test is claimed by the Python regression. The single-event RTL engine and later multi-event pipeline remain hardware milestones. Python-vs-RTL comparison must be made at the agreed event-retirement/publication checkpoint, not at DMA completion.

## 7. Run commands

From the repository root:

```bash
# Run every active suite (GV, NT, PROT, REF)
python3 verification/python/run_m0_regression.py

# Run a selected subset; this is recorded as a PARTIAL run
python3 verification/python/run_m0_regression.py --only REF PROT

# Run the reference model alone
python3 verification/python/reference_model_tests/run_reference_model_tests.py

# Run the protocol suite alone
python3 verification/python/protocol_tests/run_all_prot_tests.py
```

The unified runner writes `verification/reports/evidence/m0_regression.log` and refreshes this dashboard's execution block. Native suite logs are stored alongside it in `verification/reports/evidence/`.
