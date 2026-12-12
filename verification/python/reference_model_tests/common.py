"""Shared normalized-event builders for reference-model tests."""
from __future__ import annotations

from software.reference_engine import EventFlag, EventType, NormalizedEvent, Side


def event(event_type: EventType, **overrides: int) -> NormalizedEvent:
    values = {
        "event_type": int(event_type),
        "order_id": 0,
        "new_order_id": 0,
        "side": 0,
        "price": 0,
        "quantity": 0,
        "execution_price": 0,
        "match_number": 0,
        "event_flags": 0,
        "feed_sequence_number": 1,
        "exchange_timestamp": 100,
        "session_id": 7,
    }
    values.update(overrides)
    return NormalizedEvent(**values)


def add(order_id: int, side: Side, price: int, quantity: int, **metadata: int) -> NormalizedEvent:
    return event(
        EventType.ADD,
        order_id=order_id,
        side=int(side),
        price=price,
        quantity=quantity,
        **metadata,
    )


def execute(order_id: int, quantity: int, match_number: int = 9001) -> NormalizedEvent:
    return event(
        EventType.EXECUTE,
        order_id=order_id,
        quantity=quantity,
        match_number=match_number,
        event_flags=int(EventFlag.TRADE_STATS_UPDATE),
    )


def execute_with_price(
    order_id: int,
    quantity: int,
    execution_price: int,
    printable: bool,
    match_number: int = 9002,
) -> NormalizedEvent:
    flags = (
        int(EventFlag.PRINTABLE | EventFlag.TRADE_STATS_UPDATE)
        if printable
        else 0
    )
    return event(
        EventType.EXECUTE_WITH_PRICE,
        order_id=order_id,
        quantity=quantity,
        execution_price=execution_price,
        match_number=match_number,
        event_flags=flags,
    )


def cancel(order_id: int, quantity: int) -> NormalizedEvent:
    return event(EventType.CANCEL, order_id=order_id, quantity=quantity)


def delete(order_id: int) -> NormalizedEvent:
    return event(EventType.DELETE, order_id=order_id)


def replace(old_id: int, new_id: int, price: int, quantity: int) -> NormalizedEvent:
    return event(
        EventType.REPLACE,
        order_id=old_id,
        new_order_id=new_id,
        price=price,
        quantity=quantity,
    )
