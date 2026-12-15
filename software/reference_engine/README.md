# Independent Python Reference Engine

- **Status:** Core implementation present; directed REF regression has 77 tests, SEM has four scenarios/30 checkpoints, and M0.3.4 RND replays 11,100 frozen events across three fixed seeds with 12 complete snapshots. M0.3 acceptance remains open pending complete `REF-001`–`REF-015` requirement review and final clean commit-bound acceptance.
- **Authority:** `docs/verification/verification_plan.md` M0.3 and `docs/architecture/order_book_design.md`.

This directory contains the independent Python order-book reference model used as the functional oracle for later RTL comparison. It is intentionally separate from the serializer in `software/python/` and from RTL/simulation implementation details.

The model uses software-native dictionaries and FIFO lists. It does not reproduce the RTL hash-bucket layout, pointer encoding, linked-list representation or forwarding implementation as its only correctness oracle.

The initial model supports six displayed-book operations: `ADD`, `EXECUTE`, `EXECUTE_WITH_PRICE`, `CANCEL`, `DELETE` and `REPLACE`. The book-only API rejects `TRADE` (`0x07`), `TRADE_REVERSAL` (`0x08`) and all other unsupported unsigned 8-bit event codes without changing displayed-book state. The 77-test directed REF suite includes FIFO endpoint removals, best-price promotion, model-field boundaries, invalid REPLACE fields, exhaustive unsupported-code rejection and complete per-event snapshots. The SEM suite covers four fixed stateful scenarios; the RND suite uses the versioned `sha256-domain-counter-v1` algorithm, saved inputs, per-event state digests, invariant checks, rejection atomicity and full snapshots. The project has no trade-statistics, Match Number ledger, reversal, or trade-contribution reporting subsystem.

Run its tests with:

```bash
python3 verification/python/reference_model_tests/run_reference_model_tests.py
```

The runner writes `verification/reports/evidence/reference_model.log`. A passing result proves only the Python reference-model tests at the software verification layer; it does not establish RTL, DMA, Vivado or board-level correctness.

Run deterministic randomized replay with:

```bash
python3 verification/python/randomized_replay/generate_randomized_replay.py --check
python3 verification/python/randomized_replay/run_randomized_replay.py
```

The frozen M0.3.4 corpus and algorithm definition are documented in `docs/verification/m0_3_randomized_replay.md`. The generator's `--write` mode is an intentional corpus-maintenance operation and is not part of ordinary regression.

The M0.3.5 TRACE suite maps PROT-001..PROT-013, INV-001..INV-020 and REF-001..REF-015 to executable evidence. It validates the linked catalogue entries and runs all 20 declarative invariant corruption cases.
