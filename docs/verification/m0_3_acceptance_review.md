# M0.3.5 / M0.3.6 — Formal Python-Layer Acceptance Review

**Decision:** ACCEPTED at the Python verification layer.
**Review date:** 15 December 2026.
**Authority:** `verification_plan.md` §4.2.2 and the M0.3 acceptance criteria in §4.2.
**Scope:** Independent Python reference model, directed and stateful semantic verification, deterministic randomized replay, and machine-readable traceability.

## 1. Acceptance decision

M0.3 is accepted as the independent software oracle for the six supported displayed-book operations: `ADD`, `EXECUTE`, `EXECUTE_WITH_PRICE`, `CANCEL`, `DELETE` and `REPLACE`. The review found the implementation, directed tests, semantic vectors, randomized corpus, invariant checks and requirement mappings consistent with the documented M0.3 scope. The commit-bound eight-suite regression passed with no failed, blocked or unrun active suites.

This decision does **not** accept M0.4, M0.5, RTL, AXI/DMA, synthesis, timing closure, Zynq integration or physical-board behaviour. M0 remains OPEN.

## 2. REF-001 through REF-015 review

| Review area | Disposition | Evidence reviewed |
|---|---|---|
| REF-001 — empty state | Accepted | Empty order/level maps, unavailable best prices/spread, zero counts; directed construction test |
| REF-002 — basic order/level state | Accepted | BUY/SELL separation, shared level creation/reuse, derived aggregates; directed tests and SEM lifecycle |
| REF-003 — FIFO priority | Accepted | Append order, partial update preservation, head/middle/tail removal and REPLACE-to-tail behaviour; directed tests and SEM-003 |
| REF-004 — price ordering/best prices | Accepted | Descending BUY and ascending SELL views, empty-side handling, best-price promotion and negative mathematical spread for crossed books; directed tests and SEM-002 |
| REF-005 — ADD | Accepted | Valid ADD, duplicate ID, zero/range boundaries, order/level capacity policy; directed tests and SEM/RND |
| REF-006 — CANCEL | Accepted | Partial/full cancellation, unknown ID, zero/excess quantity and empty-level removal; directed tests and SEM/RND |
| REF-007 — DELETE | Accepted | Sole/head/middle/tail removal, unknown ID and level cleanup; directed tests and SEM/RND |
| REF-008 — EXECUTE | Accepted | Partial/full execution, unknown ID and over-remaining quantity; directed tests and semantic lifecycle |
| REF-009 — EXECUTE_WITH_PRICE | Accepted | Resting order reduced at its stored display level; directed tests and SEM lifecycle |
| REF-010 — REPLACE | Accepted | New identity, old identity removal, destination-level handling, capacity reuse and FIFO-tail priority; directed tests and SEM vectors |
| REF-011 — unsupported event codes | Accepted | All 250 unsupported values in the unsigned 8-bit domain rejected without snapshot mutation |
| REF-012 — rejection atomicity | Accepted | Complete snapshot equality for rejected semantic events; directed tests and SEM-004 |
| REF-013 — invariants | Accepted | INV-001..INV-020, directed checker tests, 20 declarative corruption cases, SEM snapshot consistency and RND per-event checks |
| REF-014 — mixed directed sequence | Accepted | Four frozen semantic scenarios, 30 events and 30 complete post-event snapshots |
| REF-015 — deterministic randomized sequence | Accepted | Three fixed seed/length streams, 11,100 events, four known-answer checks, byte-identical regeneration, per-event result/error/invariant/digest checks and 12 complete snapshots |

The machine-readable catalogue `verification/traceability/reference_requirements_v1.json` contains all 15 REF entries. TRACE verifies referenced implementation files, Python test methods, vector files/selectors, case-catalogue selectors and evidence paths. The manual review above addresses the additional question TRACE cannot answer by path validation alone: whether the mapped implementation and test intent actually correspond to the requirement.

## 3. INV-001 through INV-020 review

All 20 structural invariants have implementation in `software/reference_engine/invariants.py`, directed regression coverage in `test_invariants.py`, and a JSON-defined corruption scenario in `verification/traceability/invariant_cases_v1.json`. TRACE executes each mutation and requires the exact expected violation-code set. Some corruptions intentionally trigger more than one invariant because one structural defect can violate multiple consistency rules. The checker reports corruption and does not repair or mutate the book.

Disposition: **20/20 reviewed and executable; accepted at the Python layer.**

## 4. PROT-001 through PROT-013 traceability review

The 13 protocol catalogue entries were checked for stable identifier inventory, implementation/test references and evidence mapping. PROT-013 additionally guards the normalized-event fixture inventory and the documented REPLACE cross-property limitation. These are existing M0.1/M0.2 protocol-contract checks; their inclusion in M0.3.5 traceability does not reopen or expand their accepted scope. TRACE reports 13/13 mapped.

Disposition: **13/13 mapped and accepted as traceability entries; protocol behaviour remains host-side only.**

## 5. SEM and RND review

- **SEM:** four named scenarios, 30 ordered events and 30 complete expected snapshots. The runner validates schemas, event order, expected result/error, full snapshots, rejection atomicity and snapshot consistency.
- **RND:** three fixed seed/length streams (100, 1,000 and 10,000 events; 11,100 total), four random-stream known-answer checks, byte-identical corpus regeneration, per-event result/error/invariant/state-digest comparisons and 12 complete checkpoints. The generator and replay runner are separate; normal regression does not rewrite the frozen corpus.

Disposition: **SEM and RND accepted as deterministic Python reference-model evidence.**

## 6. Regression and evidence gate

M0.3.6 requires a clean commit-bound run after all source/documentation changes have been committed. The acceptance run must record the source commit as `Git HEAD`, a clean pre-run working tree, zero untracked files, and PASS for all eight active suites: GV, GEN, NT, PROT, REF, SEM, RND and TRACE. Refreshed run evidence is then committed separately from the source changes.

The run's authoritative record is `verification/reports/evidence/m0_regression.log`; suite-native records are stored alongside it. The recorded counts are distinct units and must not be added together.

## 7. Explicit scope boundaries and non-blocking decisions

1. **Python model versus ARM feed processing:** this model consumes normalized events. Raw ITCH parsing, feed-wide sequence accounting, non-book message skipping, MoldUDP64 recovery and instrument filtering belong to the ARM/feed layer, not the M0.3 order-book oracle. The model preserves source sequence metadata and accepts increasing sequence values with gaps; PROT-012 checks this filtered-sequence-gap behaviour.
2. **SPREAD register IF-16:** the Python model returns `None` when either side is empty and otherwise returns mathematical `best_ask - best_bid` (which can be negative for a crossed book). IF-16 remains open for the 32-bit hardware register's signedness, crossed-book representation and overflow policy. This is a separate software-visible ABI decision and does not invalidate the Python model's logical spread calculation. Do not freeze or consume register `0x1DC` until IF-16 is resolved.
3. **Hardware equivalence:** no RTL implementation, C/SystemVerilog shared definitions, AXI/DMA execution, synthesis, timing closure, Zynq integration or Arty Z7-20 board behaviour is accepted by this milestone.
4. **M0.5:** the registry-driven regression infrastructure is exercised by the eight-suite run, but its separate milestone acceptance review remains open.

## 8. Final disposition

| Item | Result |
|---|---|
| REF-001..REF-015 | 15/15 reviewed and accepted at Python layer |
| INV-001..INV-020 | 20/20 implemented, corruption-tested and accepted at Python layer |
| PROT-001..PROT-013 | 13/13 traceability entries validated |
| SEM | 4 vectors / 30 complete checkpoints passed |
| RND | 3 streams / 11,100 events / 12 complete checkpoints passed |
| TRACE | 48/48 identifiers indexed; 290 catalogue/master-index references checked; PASS |
| Unified regression | 8 passed, 0 failed, 0 blocked, 0 active suites not run |
| M0.3 | **ACCEPTED — Python verification layer only** |
| M0 overall | **OPEN** — M0.4 and M0.5 remain |
