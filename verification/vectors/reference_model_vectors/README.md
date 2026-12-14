# Reference-model vectors

- `semantic_order_book_v1.json` — M0.3.3 versioned stateful scenarios, expected result/error classifications and complete expected snapshots after every event. Schema: `verification/schemas/semantic_order_book_v1.schema.json`. Runner: `verification/python/semantic_vectors/run_semantic_vectors.py`. Version: `M03-SEMANTIC-ORDER-BOOK-V1` 1.0.0.
- `randomized_order_book_v1.json` — M0.3.4 frozen deterministic state-aware replay corpus. It contains three fixed seed/length streams (100, 1,000 and 10,000 events), per-event expected status/error and state SHA-256, plus four full snapshots per stream. Schema: `verification/schemas/randomized_order_book_v1.schema.json`. Runner: `verification/python/randomized_replay/run_randomized_replay.py`. Version: `M03-RANDOMIZED-ORDER-BOOK-V1` 1.0.0.

The generators are separate from normal replay: semantic expectations and randomized expected results are checked-in test data. Use generator `--check` for read-only byte-identical verification. Use `--write` only after an intentional, reviewed change to the vector-generation algorithm or reference model.
