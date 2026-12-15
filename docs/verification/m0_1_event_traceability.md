# M0.1 — Six-Operation Normalized-Event Contract and Traceability

**Project:** FPGA-Accelerated Real-Time Financial Market-Data Processing Engine
**Milestone:** M0.1 — Golden-vector specification and normalized-event contract
**Status:** M0.1 contract review completed. The field map and six-operation validity matrix were cross-checked against `market_data_protocol.md` §9.3; PROT-001/PROT-013 establish the eight-example oracle/serializer/schema intersection; M0.1 contract is accepted at the host-side specification and Python verification level.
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
| Event Type: unsigned 8-bit and one of `0x01`–`0x06` | Protocol §9.3, §9.4 | `event_serializer.validate_normalized_event`; `reference_engine.model.OrderBook._validate_event`; JSON Schema `event_type.enum` | `NT-001`; `PROT-001`; `PROT-009-001..005`; `PROT-011-001..030` (six operation classes) | **Implemented + tested at Python level.** PROT-009 invokes the semantic serializer path for unsupported codes; PROT-011 invokes both the serializer and independent order-book model for event-specific rejects. No RTL evidence. |
| Order Reference Number: unsigned 64-bit; non-zero for all six operations | Protocol §9.3.3 | Serializer validator and reference-model per-operation checks | `NT-004`; `PROT-001`; `PROT-011-001`, `005`, `010`, `015`, `020`, `025` | **Implemented + tested at Python level.** Zero IDs are rejected independently for ADD, EXECUTE, EXECUTE_WITH_PRICE, CANCEL, DELETE and REPLACE; each case also proves no book mutation. |
| New Order Reference Number: unsigned 64-bit; zero except REPLACE; REPLACE must be non-zero and differ from old ID | Protocol §9.3.3 | Serializer validator; reference-model REPLACE validator; schema enforces zero/non-zero condition (not cross-field inequality) | `PROT-001`; `PROT-011-002`, `007`, `012`, `017`, `021`, `026`, `027` | **Implemented + tested at Python level.** All non-REPLACE operations reject a non-zero New ID; REPLACE rejects zero and equal old/new IDs. Schema alone cannot enforce cross-property inequality, so the executable semantic validators remain normative. |
| Side: unsigned 1-bit; ADD only, values 0/1; otherwise zero | Protocol §9.3.3 | Serializer validator; model validator; JSON Schema enum and event conditionals | `GV-002`; `NT-003`; `PROT-001` ADD BUY/SELL; `PROT-011-008`, `013`, `018`, `022`, `030` | **Implemented + tested at Python level.** Non-zero Side is rejected for EXECUTE, EXECUTE_WITH_PRICE, CANCEL, DELETE and REPLACE; both legal ADD sides are covered by PROT-001. |
| Price: unsigned 32-bit; non-zero for ADD/REPLACE; zero otherwise | Protocol §9.3.3 | Serializer validator; model validator; JSON Schema conditionals | `GV-002`, `GV-005`, `GV-006`; `PROT-001`; `PROT-002`; `PROT-011-003`, `009`, `014`, `019`, `023`, `028` | **Implemented + tested at Python level.** ADD/REPLACE zero prices and non-zero unused Price for the four non-price-bearing operations are explicitly rejected. |
| Quantity: unsigned 32-bit; non-zero for ADD/EXECUTE/EXECUTE_WITH_PRICE/CANCEL/REPLACE; zero for DELETE | Protocol §9.3.3 | Serializer validator; model validator; JSON Schema conditionals | `PROT-001`, `PROT-002`; `PROT-011-004`, `006`, `011`, `016`, `024`, `029` | **Implemented + tested at Python level.** Zero quantity is rejected for all five quantity-bearing operations; non-zero DELETE quantity is rejected. |
| Execution Price: unsigned 32-bit but reserved-zero in this profile | Protocol §9.3 and §9.3.3 | Serializer, protocol oracle, model; schema `const: 0` | `PROT-010-001`; reference-model reserved-field check | **Implemented + tested through a shared pre-dispatch gate.** The normative semantic validators check this field before branching on event type, so one in-range non-zero mutation exercises the same unconditional rule for all six operations. No RTL evidence. |
| Match Number: unsigned 64-bit but reserved-zero in this profile | Protocol §9.3 and §9.3.3 | Serializer, protocol oracle, model; schema `const: 0` | `PROT-010-002`; reference-model reserved-field check | **Implemented + tested through a shared pre-dispatch gate.** The field is rejected before event-specific dispatch, independently of which of the six supported operations follows. No RTL evidence. |
| Event Flags: unsigned 8-bit but reserved-zero in this profile | Protocol §9.3.2–9.3.3 | Serializer, protocol oracle, model; schema `const: 0` | `PROT-010-003`; reference-model reserved-field check | **Implemented + tested through a shared pre-dispatch gate.** The field is rejected before event-specific dispatch, independently of which of the six supported operations follows. No RTL evidence. |
| Feed Sequence Number: unsigned 64-bit source sequence metadata | Protocol §9.3.3, §9.4.1; sequence rules §6–8 | Serializer width check; model width check; ARM software architecture assigns/retains source sequence | `PROT-002` maximum-value image; `PROT-012` zero/max endpoints, invalid negative/overflow/type cases, canonical extraction and non-consecutive 500→503 sequence acceptance | **Implemented + boundary-tested at Python level.** Zero and `2^64-1` are accepted and recovered exactly from the serialized payload; negative, boolean and `2^64` values are rejected by the oracle, serializer and model. Sequence gaps remain permitted; no gap rejection is added to the book model. |
| Exchange Timestamp: 64-bit container, source 48-bit value zero-extended | Protocol §4.4, §9.3.3 | Serializer validator and reference model enforce `0 <= value < 2^48`; schema maximum is `2^48-1` | `PROT-010-004`; `PROT-012` zero/max endpoints, negative, `2^48`, 64-bit overflow and Boolean cases; canonical field extraction | **Implemented + boundary-tested at Python level.** Zero and `2^48-1` are accepted and recovered exactly; negative, `2^48`, `2^64` and Boolean values are rejected by the oracle, serializer and model. |
| Internal Stream Session ID: unsigned 32-bit; must match active epoch at runtime | Protocol §9.3.3, §9.7.1; interface §5 | Serializer width validator; `OrderBook(expected_session_id=...)` checks runtime equality; PL active-session check specified in interface | `PROT-008` configured-session `OrderBook` API; `PROT-012` zero/max endpoints, invalid negative/overflow/type and constructor-configuration cases; `test_book_state.py::test_expected_session_configuration` | **Configured runtime API and boundary-tested at Python level.** Matching events are applied; stale/future sessions return `SESSION_MISMATCH`, preserve the complete book snapshot and leave `BOOK_VALID` asserted. IDs 0 and `2^32-1` are accepted when configured; out-of-range/non-integer configurations are rejected. No RTL evidence. |
| Exact object shape: all 12 fields present, no additional keys | Protocol §9.3 | Serializer validator and protocol oracle; schema `required` and `additionalProperties:false` | `NT-007` missing field; `PROT-010-005` extra property | **Implemented + tested** at Python validator level. Automated schema regression validates all 89 normalized-event instances discovered across the checked-in PROT fixtures and all seven NT negative inputs, including NT-007 missing-field rejection; see PROT-013. |
| Integer types: reject floats and booleans | Protocol §9.3 conventions / Python contract | Serializer and reference model accept integer-valued `int`/`IntEnum` instances but explicitly reject Boolean and non-integer values | `NT-005` float; `NT-006` Boolean | **Implemented + tested** for one field. Broader per-field type mutation is useful but lower priority after one common field-iteration validation routine is independently tested. |
| Canonical serialization: 465 bits → 59 bytes; seven low-order pad bits zero | Protocol §9.3, §9.5 | `event_serializer.pack_event_payload` and `serialize_event` | `GV-001..GV-007`; `PROT-002`; `PROT-003` | **Implemented + tested** for supplied golden patterns. These are bit-layout tests, not semantic acceptance tests; arbitrary patterns are intentionally legal at the low-level packer boundary. |

## 6. Test inventory relevant to M0.1

| Test ID / test group | Current role | What it does not prove |
|---|---|---|
| `GV-001..GV-007` | Low-level bit packing, field offsets, byte order and pad bits | Does not prove the semantic six-event profile; the low-level packer intentionally accepts arbitrary in-range field patterns. |
| `NT-001..NT-007` | Field-width, negative-value, type and missing-field rejection at the low-level serializer boundary; their inputs are also reused by PROT-013 as otherwise-valid single-fault schema fixtures | Does not cover all event-specific required/unused-field combinations. PROT-013 additionally asserts each fixture's expected JSON Schema validator/property. |
| `PROT-001` | Eight valid normalized examples across the six event operations | Does not exhaustively test all field combinations. The `printable`/`nonprintable` filenames are historical labels; normalized flags remain zero in both cases. |
| `PROT-002` | Nine canonical byte-for-byte event images, including a maximum-boundary example | Confirms serializer output for supplied fixtures, not every semantic rule. |
| `PROT-003` | Seven canonical padding bits and non-zero pad mutation | Reserved event fields are covered separately by PROT-010. |
| `PROT-008` | Active/stale/unexpected session scenario through `OrderBook(expected_session_id=...)`; matching events apply and mismatches reject atomically | No RTL active-session gate evidence. |
| `PROT-009` | Five unsupported/unknown event-code cases | Must remain distinct from raw ITCH parser recognition/skip behaviour. |
| `PROT-010` | Non-zero reserved fields, timestamp upper-bound overflow and unexpected object property | Reserved-field validation is a shared pre-dispatch gate; event-specific rules are expanded separately by PROT-011. |
| `PROT-011` | Thirty event-specific invalid cases across all six operations; checks the independent protocol oracle, production semantic serializer and no-mutation behaviour of the reference order book | Host-side Python only; does not prove RTL receiver enforcement. |
| `PROT-012` | Feed-sequence/timestamp/session endpoints, malformed metadata boundaries, configured session constructor bounds, sequence-gap acceptance and canonical field extraction | Static metadata/host-model checks only; does not prove live feed sequencing or RTL session enforcement. |
| `PROT-013` | Automated Draft 2020-12 schema meta-validation; 89 PROT instances plus seven otherwise-valid NT single-fault inputs; asserts each NT fixture's expected validator/property (`enum`, `maximum`, `type` or `required`); detects incomplete event candidates; records the REPLACE old/new inequality limitation explicitly | Host-side JSON Schema fixture regression; does not replace the independent semantic oracle or production validator. |
| `test_book_state.py::test_expected_session_configuration` | Configured reference-model session acceptance, mismatch rejection and no-mutation behaviour | Host-side reference model only, not PL/RTL. |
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

M0.1 closure checklist — all contract-review items are now evidenced at the host-side specification/Python layer:

- [x] Add an explicit event/field negative-vector matrix for required, zero-only and mutually constrained fields (including REPLACE old/new ID inequality): PROT-011-001..030 pass across all six operations.
- [x] Add executable Draft 2020-12 schema validation for all discovered normalized-event instances across PROT-001..PROT-013 fixtures and all NT-001..NT-007 negative inputs (PROT-013); require each otherwise-valid NT single-fault fixture to produce its expected validator/property error.
- [x] Strengthen PROT-008 to exercise `OrderBook(expected_session_id=...)`; matching sessions apply, stale/future sessions reject with `SESSION_MISMATCH`, and rejected events preserve the book snapshot.
- [x] Add explicit zero/maximum/one-past-boundary checks for Feed Sequence Number, Exchange Timestamp and Internal Stream Session ID; preserve acceptance of increasing feed-sequence gaps caused by filtering (PROT-012).
- [x] Confirm the eight PROT-001 valid examples each pass the schema (PROT-013), independent protocol oracle and semantic serializer (PROT-001).
- [x] Record the latest PROT-013 evidence and field mapping in the M0 dashboard after the complete unified regression passes.
- [x] Review the field table and vector set against `market_data_protocol.md` §9.3 and approve the versioned schema as the M0.1 reference contract; REPLACE old/new-ID inequality remains explicitly delegated to the semantic oracle/production validator because Draft 2020-12 cannot express it.
- [x] Run the complete GV/NT/PROT/REF regression from a clean source checkout; all four active suites pass and the execution evidence is recorded.

## 9. Acceptance criteria

M0.1 can be marked complete only when:

- The 12-field layout, widths, bit offsets and serialization are internally consistent.
- All six event operations have normative required/unused-field rules.
- Unsupported normalized event codes are rejected before book mutation.
- Static schema validation and runtime stream-session validation are separately tested.
- Each field/rule has at least one traceable verification case or an explicit rationale for why it is covered by a shared validator test.
- The traceability table points to current executable tests and vectors, not only planned test names.
- The M0 regression is green from a clean checkout and the evidence is recorded.

**Current conclusion:** The six-operation contract is reviewed and accepted at the host-side specification/Python level. PROT-008 exercises configured-session behaviour through the actual `OrderBook` API. PROT-012 verifies metadata minima/maxima, rejects invalid field and configuration boundaries across the independent protocol oracle, production semantic serializer and reference model, and independently extracts all fields from the canonical image. PROT-013 validates 89 normalized-event instances across 64 checked-in PROT fixture files plus the seven input objects from NT-001..NT-007, for 96 schema-checked instances: 39 schema-valid PROT instances, 49 schema-rejected PROT instances, seven NT negative inputs each rejected for its intended validator/property (NT-001/002 enum on event_type, NT-003 enum on side, NT-004 maximum on order_reference_number, NT-005/006 type on event_type, NT-007 required internal_stream_session_id), and one documented schema limitation for REPLACE old/new identifier inequality. The float and Boolean fixtures permit the companion enum error but require the integer-type error to be present. All eight PROT-001 examples pass schema validation as well as the independent protocol oracle and semantic serializer. The field widths and contiguous bit ranges match Protocol §9.3 (465 bits total); 59-byte MSB-first serialization and seven zero pad bits are consistent with 465 payload bits; the six-operation validity matrix, reserved-zero fields, 48-bit timestamp domain, 64-bit feed sequence, 32-bit session field/runtime equality, and filtered sequence-gap policy are traceable. M0.1 is accepted at the host-side contract/specification level; no RTL, DMA or board-level evidence is implied.
