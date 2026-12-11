# Independent Python Reference Engine

- **Status:** Planned; M0.3.1 contract definition is the next task.
- **Authority:** `docs/verification/verification_plan.md` M0.3 and `docs/architecture/order_book_design.md`.

This directory is the canonical home for the independent Python order-book reference model used as the functional oracle for later RTL comparison. It is intentionally separate from the serializer in `software/python/` and from RTL/simulation implementation details.

The model will use simple software data structures and logical snapshots. It must not reproduce the RTL hash-bucket layout, pointer encoding, linked-list representation or forwarding implementation as its only correctness oracle.

Planned M0.3 artefacts will be added here after the M0.3.1 contract is reviewed. No executable order-book reference model is currently included.
