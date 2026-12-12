# Reference-model semantic vectors

This directory is reserved for versioned semantic event sequences used by the
Python reference model and, later, by RTL scoreboards.

The initial reference-model test suite constructs directed normalized events
in Python so that event validity and expected logical state are easy to review.
The next vector-generation step will add JSON sequence files here. Do not copy
serializer golden vectors or PROT transport vectors into this directory:

- `golden_vectors/` verifies canonical event serialization.
- `protocol_test_vectors/` verifies normalized protocol/framing behaviour.
- `reference_model_vectors/` will verify order-book state transitions.

A future JSON vector should contain a schema/version, case ID, initial state or
setup events, ordered normalized events, expected per-event status, expected
error code where relevant, and expected logical book snapshots at checkpoints.
