"""Normalized event and result types for the independent order-book model.

This module models the project's 465-bit logical event contract. It does not
serialize events; serialization remains the responsibility of
software/python/event_serializer.py.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum, IntEnum
from typing import Optional


class Side(IntEnum):
    BUY = 0
    SELL = 1


class EventType(IntEnum):
    ADD = 0x01
    EXECUTE = 0x02
    EXECUTE_WITH_PRICE = 0x03
    CANCEL = 0x04
    DELETE = 0x05
    REPLACE = 0x06


class EventFlag(IntEnum):
    PRINTABLE = 0x01
    TRADE_STATS_UPDATE = 0x02


class EventStatus(str, Enum):
    APPLIED = "APPLIED"
    REJECTED = "REJECTED"
    CAPACITY_FAULT = "CAPACITY_FAULT"
    BOOK_INVALID = "BOOK_INVALID"


class EventError(str, Enum):
    INVALID_EVENT_OBJECT = "INVALID_EVENT_OBJECT"
    INVALID_EVENT_TYPE = "INVALID_EVENT_TYPE"
    INVALID_FIELD_TYPE = "INVALID_FIELD_TYPE"
    FIELD_OUT_OF_RANGE = "FIELD_OUT_OF_RANGE"
    INVALID_SIDE = "INVALID_SIDE"
    INVALID_ORDER_ID = "INVALID_ORDER_ID"
    INVALID_NEW_ORDER_ID = "INVALID_NEW_ORDER_ID"
    INVALID_PRICE = "INVALID_PRICE"
    INVALID_QUANTITY = "INVALID_QUANTITY"
    INVALID_MATCH_NUMBER = "INVALID_MATCH_NUMBER"
    UNUSED_FIELD_NONZERO = "UNUSED_FIELD_NONZERO"
    INVALID_EVENT_FLAGS = "INVALID_EVENT_FLAGS"
    SESSION_MISMATCH = "SESSION_MISMATCH"
    UNKNOWN_ORDER_ID = "UNKNOWN_ORDER_ID"
    DUPLICATE_ORDER_ID = "DUPLICATE_ORDER_ID"
    QUANTITY_EXCEEDS_REMAINING = "QUANTITY_EXCEEDS_REMAINING"
    ORDER_CAPACITY_EXHAUSTED = "ORDER_CAPACITY_EXHAUSTED"
    PRICE_LEVEL_CAPACITY_EXHAUSTED = "PRICE_LEVEL_CAPACITY_EXHAUSTED"
    BOOK_INVALID = "BOOK_INVALID"


@dataclass(frozen=True, slots=True)
class NormalizedEvent:
    """Project-normalized logical event, before 59-byte serialization.

    Values are represented as Python integers. Event-specific validity is
    checked by the reference engine before any book mutation.
    """

    event_type: int
    order_id: int = 0
    new_order_id: int = 0
    side: int = 0
    price: int = 0
    quantity: int = 0
    execution_price: int = 0
    match_number: int = 0
    event_flags: int = 0
    feed_sequence_number: int = 0
    exchange_timestamp: int = 0
    session_id: int = 0


@dataclass(frozen=True, slots=True)
class EventResult:
    status: EventStatus
    event_type: Optional[int]
    feed_sequence_number: Optional[int]
    error_code: Optional[EventError] = None
    message: str = ""

    @property
    def accepted(self) -> bool:
        return self.status is EventStatus.APPLIED
