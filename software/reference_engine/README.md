# Independent Python Reference Engine

- **Status:** Core implementation present; initial directed regression passed (56/56 tests on 12 December 2026). M0.3 acceptance remains open pending full `REF-001`–`REF-015` traceability, versioned semantic JSON vectors and deterministic randomized-sequence evidence.
- **Authority:** `docs/verification/verification_plan.md` M0.3 and `docs/architecture/order_book_design.md`.

This directory contains the independent Python order-book reference model used as the functional oracle for later RTL comparison. It is intentionally separate from the serializer in `software/python/` and from RTL/simulation implementation details.

The model uses software-native dictionaries and FIFO lists. It does not reproduce the RTL hash-bucket layout, pointer encoding, linked-list representation or forwarding implementation as its only correctness oracle.

The initial model supports six displayed-book operations: `ADD`, `EXECUTE`, `EXECUTE_WITH_PRICE`, `CANCEL`, `DELETE` and `REPLACE`. The book-only API rejects `TRADE` (`0x07`) and `TRADE_REVERSAL` (`0x08`) without changing displayed-book state. Trade-statistics calculations, the ARM Match Number ledger, contribution-report transport and S2MM reporting are not implemented in this stage.

Run its tests with:

```bash
python3 verification/python/reference_model_tests/run_reference_model_tests.py
```

The runner writes `verification/reports/evidence/reference_model.log`. A passing result proves only the Python reference-model tests at the software verification layer; it does not establish RTL, DMA, Vivado or board-level correctness.
