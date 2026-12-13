# M0.1 — Six-Operation Normalized-Event Contract and Traceability

**Project:** FPGA-Accelerated Real-Time Financial Market-Data Processing Engine  
**Milestone:** M0.1 — Golden-vector specification and normalized-event contract  
**Status:** Contract consolidated; traceability audit in progress; M0.1 not yet accepted  
**Normative source:** `../protocol/market_data_protocol.md`, Section 9.3–9.5  
**Related sources:** `../requirements/system_requirements.md`, `../architecture/order_book_design.md`, `../architecture/arm_fpga_interface.md`, `verification/schemas/normalized_event_v1.schema.json`

---

## 1. Purpose

This document consolidates the active normalized-event contract for the initial displayed-order-book project and maps each field and semantic rule to its current implementation and verification evidence.

The project processes exactly six normalized book operations: `ADD`, `EXECUTE`, `EXECUTE_WITH_PRICE`, `CANCEL`, `DELETE` and `REPLACE`. It does not implement normalized `TRADE` or `TRADE_REVERSAL` operations, trade statistics, a Match Number ledger, trade reversals or trade-contribution reports.

The document distinguishes:

- a rule being documented;
- a rule being implemented in a Python validator/model;
- a rule having a corresponding executable host-side test;
- a rule eventually being verified in RTL and on hardware.

A passing host-side test is not RTL or board-level evidence.

## 2. Fixed logical event representation

The logical event is exactly 465 bits. The canonical serialized image is 59 bytes, MSB-first, with seven zero padding bits appended after the 465 payload bits. This document does not change the existing ABI width, serialization length, bit offsets or AXI framing.

| Field | Width | Logical bit range | Software representation |
|---|---:|---:|---|
| Event Type | 8 | `[464:457]` | `event_type` |
| Order Reference Number | 64 | `[456:393]` | `order_reference_number` / `order_id` |
| New Order Reference Number | 64 | `[392:329]` | `new_order_reference_number` / `new_order_id` |
| Side | 1 | `[328]` | `side` |
| Price | 32 | `[327:296]` | `price` |
| Quantity | 32 | `[295:264]` | `quantity` |
| Execution Price | 32 | `[263:232]` | `execution_price` |
| Match Number | 64 | `[231:168]` | `match_number` |
| Event Flags | 8 | `[167:160]` | `event_flags` |
| Feed Sequence Number | 64 | `[159:96]` | `feed_sequence_number` |
| Exchange Timestamp | 64 | `[95:32]` | `exchange_timestamp` |
| Internal Stream Session ID | 32 | `[31:0]` | `internal_stream_session_id` / `session_id` |
| **Total** | **465** | **`[464:0]`** | |

All 12 fields are required in the logical event object. No additional properties are permitted. Each field is an unsigned integer of exactly the stated width; Python Boolean values are rejected even though `bool` is an `int` subclass.

## 3. Supported operation codes

| Code | Operation | Displayed-book effect |
|---:|---|---|
| `0x01` | `ADD` | Create a displayed order. |
| `0x02` | `EXECUTE` | Reduce the referenced resting order's remaining quantity. |
| `0x03` | `EXECUTE_WITH_PRICE` | Reduce the referenced resting order's remaining quantity. Source execution-price/printability details do not enter this book-only event. |
| `0x04` | `CANCEL` | Reduce the referenced resting order's remaining quantity. |
| `0x05` | `DELETE` | Remove the complete remaining quantity of the referenced order. |
| `0x06` | `REPLACE` | Replace the old order reference with a new reference, inheriting the original side. |

All other values, including `0x07` and `0x08`, are unsupported normalized event codes and must be rejected before book mutation. Raw ITCH messages outside the six-operation mapping remain ARM-side parse/sequence/skip responsibilities where specified; they do not become normalized FPGA operations.

## 4. Event-specific field-validity matrix

`Required/non-zero` means the field must contain a non-zero value. `Required/zero allowed` means the field is required and width-checked, but zero is not forbidden by this contract. `Zero` means the field must equal zero. `Inherited` means the value is derived from existing order-book state and the normalized field is zero.

| Field | ADD | EXECUTE | EXECUTE_WITH_PRICE | CANCEL | DELETE | REPLACE |
|---|---|---|---|---|---|---|
| Event Type | `0x01` | `0x02` | `0x03` | `0x04` | `0x05` | `0x06` |
| Order Reference Number | Non-zero | Non-zero | Non-zero | Non-zero | Non-zero | Non-zero original ID |
| New Order Reference Number | Zero | Zero | Zero | Zero | Zero | Non-zero and different from original ID |
| Side | `0` BUY or `1` SELL | Zero | Zero | Zero | Zero | Zero; inherit side from original order |
| Price | Non-zero | Zero | Zero | Zero | Zero | Non-zero replacement price |
| Quantity | Non-zero added quantity | Non-zero executed quantity | Non-zero executed quantity | Non-zero canceled quantity | Zero | Non-zero replacement quantity |
| Execution Price | Zero | Zero | Zero | Zero | Zero | Zero |
| Match Number | Zero | Zero | Zero | Zero | Zero | Zero |
| Event Flags | Zero | Zero | Zero | Zero | Zero | Zero |

Additional common metadata rules:

| Field | Rule |
|---|---|
| Feed Sequence Number | Unsigned 64-bit source MoldUDP64 message-sequence metadata. Preserve the assigned source value. Do not require selected-instrument event sequence values to be consecutive: messages for other instruments and non-book messages consume feed sequence positions before filtering/skipping. The FPGA event stream itself must preserve accepted-event order. |
| Exchange Timestamp | Unsigned 64-bit container carrying the original 48-bit ITCH nanoseconds-since-midnight value zero-extended to 64 bits. Valid range: `0` through `2^48 - 1`; bits `[63:48]` must be zero. |
| Internal Stream Session ID | Unsigned 32-bit ARM-assigned stream-epoch identifier. It is distinct from the 10-byte MoldUDP64 session. At runtime the event value must equal the currently configured/active stream-session ID. Whether an ID value of zero is currently active is a runtime configuration fact, not a separate reserved-value rule in the field encoding. |

The normalized interface deliberately sets `execution_price`, `match_number` and `event_flags` to zero for every supported event. Source ITCH messages may contain corresponding values, but those source-only fields are parsed/validated at the ARM boundary and are not forwarded as book-engine semantics.

## 5. Field-to-implementation and field-to-test traceability

Status vocabulary:

- **Implemented + tested:** implementation and a relevant executable host-side check exist.
- **Implemented; partial coverage:** implementation exists, but the test set does not exercise all specified branches/boundaries.
- **Runtime/configuration check:** validity depends on active configuration/state and cannot be expressed by the static JSON Schema alone.
- **No RTL evidence:** all current evidence is host-side Python only.

| Field / rule | Contract location | Implementation evidence | Existing verification evidence | Coverage assessment / gap |
|---|---|---|---|---|
| Event Type: unsigned 8-bit and one of `0x01`–`0x06` | Protocol §9.3, §9.4 | `event_serializer.validate_normalized_event`; `reference_engine.model.OrderBook._validate_event`; JSON Schema `event_type.enum` | `NT-001` width overflow; `PROT-001` valid examples; `PROT-009-001..005` unsupported codes; `REF` sequence tests reject 7/8 | **Implemented + tested.** Add a direct semantic-validator test for each unsupported-code vector and preserve the no-mutation assertion at the model boundary. No RTL evidence. |
| Order Reference Number: unsigned 64-bit; non-zero for all six operations | Protocol §9.3.3 | Serializer validator and reference-model per-operation checks | `NT-004` 64-bit overflow; `PROT-001` valid examples; `REF` operation tests | **Implemented; partial coverage.** No protocol-vector matrix yet proves zero order ID is rejected separately for each event. |
| New Order Reference Number: unsigned 64-bit; zero except REPLACE; REPLACE must be non-zero and differ from old ID | Protocol §9.3.3 | Serializer validator; reference-model REPLACE validator; schema enforces zero/non-zero condition (not cross-field inequality) | `PROT-001` REPLACE valid vector; `test_replace.py` tests duplicate/invalid replacement conditions | **Implemented; partial coverage.** Add direct protocol negative vectors for non-zero unused New ID and equal old/new IDs. Schema alone cannot enforce cross-property inequality; semantic validator must. |
| Side: unsigned 1-bit; ADD only, values 0/1; otherwise zero | Protocol §9.3.3 | Serializer validator; model validator; JSON Schema enum and event conditionals | `GV-002` side/price/quantity bit pattern; `NT-003` one-bit overflow; `PROT-001` ADD BUY/SELL; `test_add.py` invalid-side test | **Implemented + tested**, but add protocol-level non-zero Side negatives for non-ADD event types to complete interface-boundary traceability. |
| Price: unsigned 32-bit; non-zero for ADD/REPLACE; zero otherwise | Protocol §9.3.3 | Serializer validator; model validator; JSON Schema conditionals | `GV-002`, `GV-005`, `GV-006`; `PROT-001`; `PROT-002`; REF ADD/REPLACE tests | **Implemented; partial coverage.** Add explicit zero-price ADD/REPLACE and non-zero unused-price vectors at protocol boundary. |
| Quantity: unsigned 32-bit; non-zero for ADD/EXECUTE/EXECUTE_WITH_PRICE/CANCEL/REPLACE; zero for DELETE | Protocol §9.3.3 | Serializer validator; model validator; JSON Schema conditionals | `PROT-001`, `PROT-002`; REF operation tests include zero CANCEL and non-zero DELETE rejections | **Implemented; partial coverage.** Add protocol vectors for zero quantity on each quantity-bearing operation and non-zero DELETE quantity. |
| Execution Price: unsigned 32-bit but reserved-zero in this profile | Protocol §9.3.2–9.3.3 | Serializer, protocol oracle, model; schema `const: 0` | `PROT-010-001`; `test_execute_with_price.py` reserved-field test | **Implemented; partial coverage.** Current protocol vector mutates this field on ADD only; add cross-operation coverage or document one global pre-dispatch reserved-field gate as the normative verification target. |
| Match Number: unsigned 64-bit but reserved-zero in this profile | Protocol §9.3.2–9.3.3 | Serializer, protocol oracle, model; schema `const: 0` | `PROT-010-002`; `test_execute_with_price.py` reserved-field test | **Implemented; partial coverage.** Same cross-operation coverage note as Execution Price. |
| Event Flags: unsigned 8-bit but reserved-zero in this profile | Protocol §9.3.2–9.3.3 | Serializer, protocol oracle, model; schema `const: 0` | `PROT-010-003`; `test_execute_with_price.py` reserved-field test | **Implemented; partial coverage.** Same cross-operation coverage note as Execution Price. |
| Feed Sequence Number: unsigned 64-bit source sequence metadata | Protocol §9.3.3, §9.4.1; sequence rules §6–8 | Serializer width check; model width check; ARM software architecture assigns/retains source sequence | `GV-006` all-ones bit packing; `PROT-002` boundary ADD vector has maximum 64-bit sequence; feed sequencing is separately specified | **Implemented; limited field-focused tests.** Add a dedicated round-trip assertion for sequence field offset/value and state explicitly that filtered-event gaps are permitted while accepted normalized event order is preserved. No requirement to force non-zero or consecutive selected-event values. |
| Exchange Timestamp: 64-bit container, source 48-bit value zero-extended | Protocol §4.4, §9.3.3 | Serializer validator and reference model enforce `< 2^48`; schema maximum is `2^48-1` | `PROT-010-004`; `test_execute_with_price.py::test_timestamp_must_fit_source_itch_width`; `PROT-002` boundary ADD vector contains max valid timestamp | **Implemented + tested.** Add explicit zero-timestamp and exact-max-timestamp assertions to make both endpoints obvious in the trace. |
| Internal Stream Session ID: unsigned 32-bit; must match active epoch at runtime | Protocol §9.3.3, §9.6; interface §5 | Serializer width validator; `OrderBook(expected_session_id=...)` checks runtime equality; PL active-session check specified in interface | `PROT-008` reference rule; `test_book_state.py::test_expected_session_configuration`; `PROT-002` max 32-bit session ID | **Runtime/configuration check; partially evidenced.** `PROT-008` calculates ACCEPT/REJECT from the vector rather than invoking the configured model/session-gate API. Strengthen it to call the runtime check directly. No RTL evidence. |
| Exact object shape: all 12 fields present, no additional keys | Protocol §9.3 | Serializer validator and protocol oracle; schema `required` and `additionalProperties:false` | `NT-007` missing field; `PROT-010-005` extra property | **Implemented + tested** at Python validator level. Add an automated test that validates every valid PROT-001 fixture against the checked-in JSON Schema itself. |
| Integer types: reject floats and booleans | Protocol §9.3 conventions / Python contract | Serializer uses `type(value) is int`; reference model rejects bool and non-integer | `NT-005` float; `NT-006` Boolean | **Implemented + tested** for one field. Broader per-field type mutation is useful but lower priority after one common field-iteration validation routine is independently tested. |
| Canonical serialization: 465 bits → 59 bytes; seven low-order pad bits zero | Protocol §9.3, §9.5 | `event_serializer.pack_event_payload` and `serialize_event` | `GV-001..GV-007`; `PROT-002`; `PROT-003` | **Implemented + tested** for supplied golden patterns. These are bit-layout tests, not semantic acceptance tests; arbitrary patterns are intentionally legal at the low-level packer boundary. |

## 6. Test inventory relevant to M0.1

| Test ID / test group | Current role | What it does not prove |
|---|---|---|
| `GV-001..GV-007` | Low-level bit packing, field offsets, byte order and pad bits | Does not prove the semantic six-event profile; the low-level packer intentionally accepts arbitrary in-range field patterns. |
| `NT-001..NT-007` | Field-width, negative-value, type and missing-field rejection at the low-level serializer boundary | Does not cover all event-specific required/unused-field combinations. |
| `PROT-001` | Eight valid normalized examples across the six event operations | Does not exhaustively test all field combinations. The `printable`/`nonprintable` filenames are historical labels; normalized flags remain zero in both cases. |
| `PROT-002` | Nine canonical byte-for-byte event images, including a maximum-boundary example | Confirms serializer output for supplied fixtures, not every semantic rule. |
| `PROT-003` | Seven canonical padding bits and non-zero pad mutation | Reserved event fields are covered separately by PROT-010. |
| `PROT-008` | Active/stale/unexpected session reference scenario | Current script does not call the configured runtime validator directly. |
| `PROT-009` | Five unsupported/unknown event-code cases | Must remain distinct from raw ITCH parser recognition/skip behaviour. |
| `PROT-010` | Non-zero reserved fields, timestamp upper-bound overflow and unexpected object property | Only one base event type is used for each reserved-field mutation; no full event-by-field matrix yet. |
| `test_book_state.py::test_expected_session_configuration` | Configured reference-model session mismatch rejection | Host-side reference model only, not PL/RTL. |
| `test_add.py`, `test_execute.py`, `test_execute_with_price.py`, `test_cancel.py`, `test_delete.py`, `test_replace.py` | Model-level event operation and state transition semantics | These are order-book semantics, not a substitute for protocol boundary vectors. |

## 7. Contract decisions frozen for M0.1

1. The normalized event object contains exactly 12 fields and no extensions.
2. The logical payload remains 465 bits; canonical serialization remains 59 bytes with seven zero pad bits.
3. Only event codes `0x01` through `0x06` are accepted by this project profile.
4. `execution_price`, `match_number` and `event_flags` are zero for all six operations.
5. `EXECUTE` and `EXECUTE_WITH_PRICE` are both book quantity reductions; source execution-price, Match Number and Printable semantics are not forwarded.
6. `TRADE` and `TRADE_REVERSAL` are not normalized book operations and have no project implementation or statistics path.
7. Timestamp values are limited to the 48-bit source range and zero-extended into the 64-bit event field.
8. Feed sequence values are preserved source metadata. Selected-instrument sequence values need not be consecutive because the ARM sequences before filtering.
9. Stream-session validity is a runtime equality check against the active configured session ID, not merely a static width check.
10. Low-level bit packing and semantic event acceptance are separate operations. The former verifies layout; the latter enforces the six-operation book-only profile.

## 8. M0.1 closure gaps

M0.1 must remain **OPEN** until the following are completed and evidenced:

- [ ] Add an explicit event/field negative-vector matrix for required, zero-only and mutually constrained fields (including REPLACE old/new ID inequality).
- [ ] Add an executable JSON Schema validation step for all valid normalized-event fixtures and negative schema fixtures.
- [ ] Strengthen PROT-008 to exercise the configured active-session validation API rather than deriving ACCEPT/REJECT only from a local comparison in the test script.
- [ ] Add explicit lower/upper endpoint checks for Feed Sequence Number, Exchange Timestamp and Internal Stream Session ID; preserve the rule that feed sequence gaps caused by filtering are permitted.
- [ ] Confirm the eight PROT-001 valid examples each pass the schema, independent protocol oracle and semantic serializer.
- [ ] Record test-to-field mapping and execution evidence in the M0 dashboard after the expanded tests pass.
- [ ] Review the field table and vector set against the normative protocol section and approve the versioned schema as the M0.1 reference contract.

## 9. Acceptance criteria

M0.1 can be marked complete only when:

- The 12-field layout, widths, bit offsets and serialization are internally consistent.
- All six event operations have normative required/unused-field rules.
- Unsupported normalized event codes are rejected before book mutation.
- Static schema validation and runtime stream-session validation are separately tested.
- Each field/rule has at least one traceable verification case or an explicit rationale for why it is covered by a shared validator test.
- The traceability table points to current executable tests and vectors, not only planned test names.
- The M0 regression is green from a clean checkout and the evidence is recorded.

**Current conclusion:** The six-operation contract is substantially defined and the principal Python validators agree with it. M0.1 is not closed yet because field-to-test coverage is partial in the areas identified above, and the schema is not currently exercised by the registered regression runner.