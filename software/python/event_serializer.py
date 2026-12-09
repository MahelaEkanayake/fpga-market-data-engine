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

assert PAYLOAD_WIDTH == 465

def pack_event_payload(event):
    payload = 0

    for field_name, width in FIELD_LAYOUT:
        value = event[field_name]

        # Check whether the value fits its defined field width.
        if not isinstance(value, int) or isinstance(value, bool):
            raise TypeError(f"{field_name} must be an integer")

        if value < 0 or value >= (1 << width):
            raise ValueError(
                f"{field_name} does not fit in {width} bits"
            )

        # Append the field to the payload.
        payload = (payload << width) | value

    return payload