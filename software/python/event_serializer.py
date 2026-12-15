"""Pack normalized-event fields and validate the six-operation book profile.

The low-level packer/serializer deliberately tests and preserves the fixed-width
465-bit ABI, including arbitrary bit patterns used by golden-vector tests.
Call ``validate_and_serialize_event`` at an event acceptance boundary to apply
the active six-operation book-only semantic profile before serialization.
"""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any

FIELD_LAYOUT = (
    ("event_type", 8),
    ("order_reference_number", 64),
    ("new_order_reference_number", 64),
    ("side", 1),
    ("price", 32),
    ("quantity", 32),
    ("execution_price", 32),
    ("match_number", 64),
    ("event_flags", 8),
    ("feed_sequence_number", 64),
    ("exchange_timestamp", 64),
    ("internal_stream_session_id", 32),
)

PAYLOAD_WIDTH = sum(width for _, width in FIELD_LAYOUT)
SERIALIZED_LENGTH = 59
PADDING_BITS = 7
SUPPORTED_EVENT_TYPES = frozenset((0x01, 0x02, 0x03, 0x04, 0x05, 0x06))
ITCH_TIMESTAMP_MAX = (1 << 48) - 1

assert PAYLOAD_WIDTH == 465
assert (PAYLOAD_WIDTH + PADDING_BITS) // 8 == SERIALIZED_LENGTH


def validate_normalized_event(event: Mapping[str, Any]) -> None:
    """Validate field types, widths and event-specific book-only semantics.

    Missing fields raise ``KeyError``; non-integer or boolean fields raise
    ``TypeError``; width/range/profile violations raise ``ValueError``.
    ``bool`` is rejected explicitly even though it subclasses ``int``.
    """
    if not isinstance(event, Mapping):
        raise TypeError("event must be a mapping of normalized fields")

    expected_fields = {name for name, _width in FIELD_LAYOUT}
    extra_fields = set(event.keys()) - expected_fields
    if extra_fields:
        names = ", ".join(sorted(str(name) for name in extra_fields))
        raise ValueError(f"unexpected normalized event field(s): {names}")

    values: dict[str, int] = {}
    for field_name, width in FIELD_LAYOUT:
        if field_name not in event:
            raise KeyError(f"missing normalized event field: {field_name}")
        value = event[field_name]
        if isinstance(value, bool) or not isinstance(value, int):
            raise TypeError(f"{field_name} must be an integer (boolean is not accepted)")
        if value < 0 or value >= (1 << width):
            raise ValueError(f"{field_name} does not fit in {width} bits")
        values[field_name] = value

    code = values["event_type"]
    if code not in SUPPORTED_EVENT_TYPES:
        raise ValueError(
            f"unsupported normalized event_type 0x{code:02X}; "
            "only book operations 0x01 through 0x06 are supported"
        )

    if values["exchange_timestamp"] > ITCH_TIMESTAMP_MAX:
        raise ValueError("exchange_timestamp exceeds the 48-bit source timestamp range")

    # These fields are retained in the original wire layout but are reserved
    # zero in the current six-operation displayed-book capability profile.
    for field_name in ("execution_price", "match_number", "event_flags"):
        if values[field_name] != 0:
            raise ValueError(f"{field_name} must be zero in the book-only profile")

    order_id = values["order_reference_number"]
    new_order_id = values["new_order_reference_number"]
    side = values["side"]
    price = values["price"]
    quantity = values["quantity"]

    def require_zero(*field_names: str) -> None:
        for name in field_names:
            if values[name] != 0:
                raise ValueError(f"{name} must be zero for event_type 0x{code:02X}")

    def require_nonzero(field_name: str, value: int) -> None:
        if value == 0:
            raise ValueError(f"{field_name} must be non-zero for event_type 0x{code:02X}")

    if code == 0x01:  # ADD
        require_nonzero("order_reference_number", order_id)
        if side not in (0, 1):  # Also explicit in case the field width changes.
            raise ValueError("side must be 0 (BUY) or 1 (SELL) for ADD")
        require_nonzero("price", price)
        require_nonzero("quantity", quantity)
        require_zero("new_order_reference_number")
    elif code in (0x02, 0x03):  # EXECUTE / EXECUTE_WITH_PRICE
        require_nonzero("order_reference_number", order_id)
        require_nonzero("quantity", quantity)
        require_zero("new_order_reference_number", "side", "price")
    elif code == 0x04:  # CANCEL
        require_nonzero("order_reference_number", order_id)
        require_nonzero("quantity", quantity)
        require_zero("new_order_reference_number", "side", "price")
    elif code == 0x05:  # DELETE
        require_nonzero("order_reference_number", order_id)
        require_zero("new_order_reference_number", "side", "price", "quantity")
    elif code == 0x06:  # REPLACE
        require_nonzero("order_reference_number", order_id)
        require_nonzero("new_order_reference_number", new_order_id)
        if order_id == new_order_id:
            raise ValueError("REPLACE new order ID must differ from original order ID")
        require_nonzero("price", price)
        require_nonzero("quantity", quantity)
        require_zero("side")


def pack_event_payload(event: Mapping[str, Any]) -> int:
    """Pack field-width-valid input into the 465-bit logical integer.

    This is a low-level bit-layout operation, not semantic event validation.
    It intentionally accepts any in-range field pattern so the golden-vector
    suite can verify field offsets, concatenation and padding independently.
    """
    if not isinstance(event, Mapping):
        raise TypeError("event must be a mapping of normalized fields")
    expected_fields = {name for name, _width in FIELD_LAYOUT}
    extra_fields = set(event.keys()) - expected_fields
    if extra_fields:
        names = ", ".join(sorted(str(name) for name in extra_fields))
        raise ValueError(f"unexpected normalized event field(s): {names}")

    payload = 0
    for field_name, width in FIELD_LAYOUT:
        if field_name not in event:
            raise KeyError(f"missing normalized event field: {field_name}")
        value = event[field_name]
        if isinstance(value, bool) or not isinstance(value, int):
            raise TypeError(f"{field_name} must be an integer")
        if value < 0 or value >= (1 << width):
            raise ValueError(f"{field_name} does not fit in {width} bits")
        payload = (payload << width) | value
    return payload


def serialize_event(event: Mapping[str, Any]) -> bytes:
    """Serialize field-width-valid input into the canonical 59-byte image.

    Semantic acceptance is separate; use ``validate_and_serialize_event``
    before an event enters the active displayed-book processing path.
    """
    payload = pack_event_payload(event)
    return (payload << PADDING_BITS).to_bytes(SERIALIZED_LENGTH, byteorder="big")


def validate_and_serialize_event(event: Mapping[str, Any]) -> bytes:
    """Validate six-operation book semantics, then serialize the event image."""
    validate_normalized_event(event)
    return serialize_event(event)
