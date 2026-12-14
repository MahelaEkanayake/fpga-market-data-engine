# Generated Verification Vectors

Generated vectors are versioned, deterministic test inputs whose generator, algorithm, seed and source hash are stored with the artifact. They are not hand-edited. Update them by running the associated generator's explicit write mode, review the diff, and then run its read-only check and the full regression.

- [`normalized_event_v1/m02_generated_events_v1.json`](normalized_event_v1/m02_generated_events_v1.json) — M0.2 deterministic 60-event corpus of normalized-event-profile-valid objects (10 per supported operation). It does not model state-dependent book transitions; those belong to M0.3.

The hand-authored golden vectors remain in `../golden_vectors/`; negative fixtures remain in `../negative_test_vectors/`; protocol-specific fixtures remain in `../protocol_test_vectors/`. Generated semantic order-book sequences are a separate M0.3 deliverable and are not claimed by the M0.2 event corpus.
