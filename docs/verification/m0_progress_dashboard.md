# M0 Progress Dashboard

**Project:** FPGA-Accelerated Real-Time Financial Market-Data Processing Engine
**Target:** Digilent Arty Z7-20 / Zynq-7020 (`XC7Z020-1CLG400C`)
**Status date:** 14 December 2026
**Authority:** `verification_plan.md` defines acceptance criteria; this dashboard summarizes current implementation and execution evidence.

## 1. Overall status

**M0 remains OPEN.** The host-side Python foundation now includes six active suites: GV, GEN, NT, PROT, REF and SEM. The reference engine is implemented and has passed its expanded 77-test directed suite. These results do not establish RTL, AXI, DMA, Zynq integration or physical-board correctness.

M0.1 contract review is accepted at the host-side specification/Python level; M0.2 is **passed and accepted**, with the source commit, clean six-suite run and separately committed evidence recorded in Git. A deterministic 60-event corpus (10 per operation), byte-for-byte regeneration, schema/oracle/serializer comparisons, 12-field boundary checks, unique vector IDs, increasing source sequence with permitted gaps, generator argument guards and reserved/padding/timestamp checks are now registered in GEN. PROT-013 now validates 89 PROT normalized-event instances and all seven NT negative inputs against the JSON Schema, with fixture-discovery guards and explicit expected validator/property assertions for every NT negative. M0.3 has 77 directed REF tests and four versioned semantic vectors with 30 complete per-event checkpoints and fixed scenario/operation/result/error coverage; SEM evidence fingerprints the vector schemas, reference-model sources, invariant checker and runner; REF-013 covers INV-001 through INV-020; deterministic randomized replay remains open. M0.4 is planned. M0.5 has a registry-driven six-suite regression runner and evidence capture; its final acceptance review remains open.

## 2. Milestone status

| Milestone | Status | Evidence currently available | Remaining work |
|---|---|---|---|
| **M0.1 — Golden-vector specification** | **Passed — contract accepted** | 465-bit logical event, 59-byte canonical image, six-operation capability, Draft 2020-12 JSON Schema, eight PROT-001 examples passing schema/oracle/serializer, PROT-011 30-case event-specific negative matrix, PROT-008 configured OrderBook session API, PROT-012 metadata boundaries/canonical extraction, PROT-013 schema regression (89 PROT instances + 7 NT inputs, each with targeted validator/property assertions), and Protocol §9.3 contract review | None at host-side contract level (RTL/hardware verification belongs to later milestones) |
| **M0.2 — Python event/protocol tools** | **Passed — accepted** | Deterministic versioned 60-object corpus (10 per operation); SHA-256-counter generator; byte-identical `--check`; JSON Schema, independent oracle and production serializer agreement; 12 field max/offset, 48 malformed, 12 missing-field, 3 reserved-zero, timestamp/padding, unique-ID, increasing-sequence and generator-argument checks; PROT-004..008 reference contracts; clean commit-bound six-suite evidence | No remaining M0.2 acceptance work; preserve the committed evidence and refresh it only when relevant source changes |
| **M0.3 — Independent Python order-book model** | **Core implemented — acceptance open** | Independent order dictionary + `(side, price)` FIFO-level model; six displayed-book operations; 77 directed tests; invariant codes INV-001..INV-020; four semantic vectors with 30 complete checkpoints | Add seeded randomized replay and saved replay inputs; complete REF-001..REF-015 acceptance mapping |
| **M0.4 — Shared C/SystemVerilog definitions** | **Planned** | Protocol and software/RTL interface documents provide the source contracts | Add shared event constants/field definitions and automated C/SystemVerilog consistency checks |
| **M0.5 — Automated verification infrastructure** | **Core implemented — acceptance review open** | JSON suite registry; unified runner for GV/GEN/NT/PROT/REF/SEM; per-suite timeout; PASS/FAIL/BLOCKED/NOT RUN handling; child evidence preservation; logs, source manifest and Git provenance | Validate clean commit-bound repeatability and report stability; document controlled partial runs and evidence review procedure |

## 2.1 M0.1 field traceability

The consolidated six-operation event contract and field-to-test matrix are maintained in [`m0_1_event_traceability.md`](m0_1_event_traceability.md). PROT-011 adds 30 invalid cases and book no-mutation checks. PROT-008 calls the configured OrderBook session API; PROT-012 adds metadata endpoint/boundary and canonical field-extraction evidence. PROT-013 validates 89 PROT normalized-event instances plus all seven NT negative inputs, each with a targeted expected validator/property assertion (including missing-field/float/Boolean cases); M0.1 contract review is complete at the host-side specification/Python level.

## 3. Verification baseline and meaning

The latest recorded host-side results are:

| Suite | Reported unit | Result | Verification layer |
|---|---|---:|---|
| GV | Golden vectors | 7/7 passed | Python serializer |
| GEN | Generated vectors / field checks | 60 vectors; 12 fields and profile checks passed | Deterministic generator, schema, independent oracle and production serializer |
| NT | Negative cases | 7/7 passed | Python input validation |
| PROT | Test scripts | 13/13 passed | Python protocol/reference checks |
| REF | Directed unit tests | 77/77 passed | Python order-book reference model |
| SEM | Stateful semantic vectors | 4 vectors / 30 checkpoints passed | Python order-book reference model and JSON Schema |

These units are different and must not be added and described as a single assertion count. A passing suite proves only the checks implemented in that suite. In particular, PROT-004/006/007 are Python reference checks, not an RTL AXI adapter, DMA or hardware handshake result. REF tests the software oracle, not the FPGA design.

### Latest unified regression execution

<!-- UNIFIED_REGRESSION_RESULTS_START -->
Run timestamp (UTC): `2026-12-14T16:55:06+00:00`

**Active-suite result: PARTIAL — NOT ALL ACTIVE SUITES RUN**

| Suite | Result | Exit code |
|---|---|---:|
| GV | NOT RUN | — |
| GEN | NOT RUN | — |
| NT | NOT RUN | — |
| PROT | PASS | 0 |
| REF | PASS | 0 |
| SEM | NOT RUN | — |

Python: `3.14.4` (`/home/mahela-ekanayake/Desktop/fpga-market-data-engine/.venv/bin/python3`)
Source/design/vector manifest SHA-256: `b46f7b642fe65677be360888c89152a1b9d9351f92df4e6156693343d566c5f9`
Git HEAD: `b30c6c54ab48f6d0093d548efe42654093edb46b`; working tree before run: **dirty**
Tracked diff SHA-256: `5bb0b488dc010c20f35d321933c57738d0209a0cfd259a16c5293b1ab1cdd191`
Untracked content SHA-256: `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`
Combined log: `verification/reports/evidence/m0_regression.log`
Combined log SHA-256: `d443216f12919b60ec486f48873593e05e0a10bf91302c4095d4fc987ada7d56`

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

The 77 directed tests cover book state, price levels, FIFO endpoint/middle removal, best-price promotion, ADD boundaries, invalid REPLACE cases, unsupported 8-bit event codes, complete per-event snapshots, invalid-event atomicity and invariant corruption. The SEM suite replays four versioned event sequences and compares full snapshots after all 30 events. Normalized codes `0x07` and `0x08`, plus all other unsupported unsigned 8-bit event codes, are rejected; this project does not implement trade statistics, a Match Number ledger, reversals or trade-contribution/S2MM reporting.

The REF and SEM results are evidence of a working Python oracle, not proof that every minimum case in `REF-001`–`REF-015` is covered. REF-013 has directed checks for INV-001 through INV-020, including malformed keys, malformed order records/FIFO queues, cross-queue membership, Boolean/range validation, best-price derivation and non-mutation. Deterministic randomized replay is still outstanding.

## 5. Immediate development sequence

1. **Next: M0.3.4 — deterministic randomized replay.** Add seeded, state-aware event sequences; save the seed and generated inputs so failures can be reproduced exactly.
2. Complete M0.3 acceptance mapping for REF-001..REF-015, including explicit evidence or documented waivers for every requirement.
3. Implement M0.4 shared C/SystemVerilog definitions and automated consistency checks against the approved 465-bit normalized-event contract.
4. Complete the M0.5 acceptance review: verify clean commit-bound repeatability, report stability, partial-run semantics and evidence ownership.
5. Proceed to RTL/interface verification only after the software contracts are sufficiently stable.

## 6. Hardware verification boundary

No RTL source, RTL testbench, synthesized design, timing-closure result, physical DMA transfer or Arty Z7-20 board test is claimed by the Python regression. The single-event RTL engine and later multi-event pipeline remain hardware milestones. Python-vs-RTL comparison must be made at the agreed event-retirement/publication checkpoint, not at DMA completion.

## 7. Run commands

From the repository root:

```bash
# Run every active suite (GV, GEN, NT, PROT, REF, SEM)
python3 verification/python/run_m0_regression.py

# Read-only check of the checked-in M0.2 corpus
python3 verification/python/vector_generation/generate_m02_vectors.py --check

# Only after an intentional generator change: regenerate, inspect, then re-check
# python3 verification/python/vector_generation/generate_m02_vectors.py --write
# python3 verification/python/vector_generation/generate_m02_vectors.py --check

# Run a selected subset; this is recorded as a PARTIAL run
python3 verification/python/run_m0_regression.py --only REF PROT

# Run the GEN suite alone
python3 verification/python/vector_generation/run_m02_vector_checks.py

# Run the reference model alone
python3 verification/python/reference_model_tests/run_reference_model_tests.py

# Run the protocol suite alone
python3 verification/python/protocol_tests/run_all_prot_tests.py
```

The unified runner writes `verification/reports/evidence/m0_regression.log` and refreshes this dashboard's execution block. Native suite logs are stored alongside it in `verification/reports/evidence/`.
