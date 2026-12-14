# Verification JSON Schemas

## Normalized event v1

`normalized_event_v1.schema.json` describes the fixed 465-bit / 59-byte normalized-event envelope used by this repository's book-only project profile.

The active event codes are exactly:

| Code | Event |
|---:|---|
| `0x01` | `ADD` |
| `0x02` | `EXECUTE` |
| `0x03` | `EXECUTE_WITH_PRICE` |
| `0x04` | `CANCEL` |
| `0x05` | `DELETE` |
| `0x06` | `REPLACE` |

`execution_price`, `match_number` and `event_flags` remain in the unchanged wire layout but are reserved-zero fields in this profile. `exchange_timestamp` is a zero-extended 48-bit ITCH timestamp. Event-specific required and zero-valued fields are represented in the schema and independently checked by the Python protocol oracle.

The schema rejects missing/extra properties and describes JSON types, field ranges and event-specific zero/non-zero constraints. Standard JSON Schema does not express the dynamic inequality between the old and new REPLACE identifiers; the executable semantic validators enforce that rule. The RTL receiver must implement the same complete rules.

## Versioning

A backward-incompatible change to field order, field width, serialization, event meaning or capability codes requires a new normalized-event schema version and matching serializer/test-vector updates. Do not silently edit v1 to represent an incompatible wire contract.

## Randomized order-book replay v1

`randomized_order_book_v1.schema.json` defines the M0.3.4 frozen deterministic replay corpus, including its algorithm/version, seed/length inventory, normalized event records, expected result/error classifications, per-event state digests and complete checkpoints. The RND runner validates each event again with `normalized_event_v1.schema.json`. The schema is Draft 2020-12 and is meta-validated during RND execution.

## Stateful semantic order-book vectors v1

`semantic_order_book_v1.schema.json` defines the fixed M0.3.3 stateful event-vector corpus and full expected snapshots. It is exercised by the SEM runner.
