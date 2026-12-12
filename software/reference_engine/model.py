"""Independent Python reference model for the displayed order book.

The model deliberately uses dictionaries and FIFO lists. It does not mirror
RTL hash chains, DDR records, BRAM bucket tables or forwarding structures.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Iterable, Optional, Tuple

from .events import (
    EventError,
    EventFlag,
    EventResult,
    EventStatus,
    EventType,
    NormalizedEvent,
    Side,
)

_U1_MAX = (1 << 1) - 1
_U8_MAX = (1 << 8) - 1
_U32_MAX = (1 << 32) - 1
_U64_MAX = (1 << 64) - 1


@dataclass(frozen=True, slots=True)
class Order:
    order_id: int
    side: Side
    price: int
    remaining_quantity: int


@dataclass(slots=True)
class _PriceLevel:
    """Internal FIFO membership only; aggregate is independently derived."""

    order_ids: list[int]


@dataclass(frozen=True, slots=True)
class PriceLevelSnapshot:
    side: Side
    price: int
    order_ids: Tuple[int, ...]
    aggregate_quantity: int
    order_count: int


class OrderBook:
    """Logical displayed order book with the six initial book operations."""

    def __init__(
        self,
        max_orders: int = 1024,
        max_price_levels: int = 1024,
        expected_session_id: Optional[int] = None,
    ) -> None:
        self._validate_capacity("max_orders", max_orders)
        self._validate_capacity("max_price_levels", max_price_levels)
        if expected_session_id is not None:
            self._validate_unsigned("expected_session_id", expected_session_id, _U32_MAX)

        self.max_orders = max_orders
        self.max_price_levels = max_price_levels
        self.expected_session_id = expected_session_id
        self._orders: Dict[int, Order] = {}
        self._price_levels: Dict[Tuple[Side, int], _PriceLevel] = {}
        self._book_valid = True

    @staticmethod
    def _validate_capacity(name: str, value: int) -> None:
        if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
            raise ValueError(f"{name} must be a positive integer")

    @staticmethod
    def _validate_unsigned(name: str, value: int, maximum: int) -> None:
        if isinstance(value, bool) or not isinstance(value, int):
            raise ValueError(f"{name} must be an integer, not {type(value).__name__}")
        if not 0 <= int(value) <= maximum:
            raise ValueError(f"{name} must be in range 0..{maximum}")

    @staticmethod
    def _is_integer(value: object) -> bool:
        # IntEnum is accepted; bool is intentionally rejected despite being
        # an int subclass in Python.
        return isinstance(value, int) and not isinstance(value, bool)

    def _result(
        self,
        status: EventStatus,
        event: object,
        error: Optional[EventError] = None,
        message: str = "",
    ) -> EventResult:
        if isinstance(event, NormalizedEvent):
            event_type = int(event.event_type) if self._is_integer(event.event_type) else None
            sequence = (
                int(event.feed_sequence_number)
                if self._is_integer(event.feed_sequence_number)
                else None
            )
        else:
            event_type = None
            sequence = None
        return EventResult(status, event_type, sequence, error, message)

    def _reject(
        self, event: NormalizedEvent, error: EventError, message: str
    ) -> EventResult:
        return self._result(EventStatus.REJECTED, event, error, message)

    def _capacity_fault(self, event: NormalizedEvent, error: EventError, message: str) -> EventResult:
        # A true configured-capacity exhaustion invalidates the book according
        # to the selected project policy. The event's data structures remain
        # unmodified.
        self._book_valid = False
        return self._result(EventStatus.CAPACITY_FAULT, event, error, message)

    def _validate_event(self, event: object) -> Optional[Tuple[EventError, str]]:
        if not isinstance(event, NormalizedEvent):
            return EventError.INVALID_EVENT_OBJECT, "Input must be a NormalizedEvent instance"

        fields = {
            "event_type": (_U8_MAX, event.event_type),
            "order_id": (_U64_MAX, event.order_id),
            "new_order_id": (_U64_MAX, event.new_order_id),
            "side": (_U1_MAX, event.side),
            "price": (_U32_MAX, event.price),
            "quantity": (_U32_MAX, event.quantity),
            "execution_price": (_U32_MAX, event.execution_price),
            "match_number": (_U64_MAX, event.match_number),
            "event_flags": (_U8_MAX, event.event_flags),
            "feed_sequence_number": (_U64_MAX, event.feed_sequence_number),
            "exchange_timestamp": (_U64_MAX, event.exchange_timestamp),
            "session_id": (_U32_MAX, event.session_id),
        }
        for name, (maximum, value) in fields.items():
            if not self._is_integer(value):
                return EventError.INVALID_FIELD_TYPE, f"{name} must be an integer"
            if not 0 <= int(value) <= maximum:
                return EventError.FIELD_OUT_OF_RANGE, f"{name} is outside its unsigned field width"

        try:
            event_type = EventType(event.event_type)
        except ValueError:
            return EventError.INVALID_EVENT_TYPE, f"Unsupported book event type: {event.event_type}"

        if self.expected_session_id is not None and event.session_id != self.expected_session_id:
            return EventError.SESSION_MISMATCH, (
                f"Expected session {self.expected_session_id}, received {event.session_id}"
            )

        def unused_zero(**values: int) -> Optional[Tuple[EventError, str]]:
            for field_name, value in values.items():
                if value != 0:
                    return EventError.UNUSED_FIELD_NONZERO, (
                        f"{field_name} must be zero for {event_type.name}"
                    )
            return None

        def positive(name: str, value: int) -> Optional[Tuple[EventError, str]]:
            if value == 0:
                code = EventError.INVALID_ORDER_ID if name == "order_id" else EventError.INVALID_QUANTITY
                if name == "price" or name == "execution_price":
                    code = EventError.INVALID_PRICE
                elif name == "new_order_id":
                    code = EventError.INVALID_NEW_ORDER_ID
                elif name == "match_number":
                    code = EventError.INVALID_MATCH_NUMBER
                return code, f"{name} must be non-zero"
            return None

        if event_type is EventType.ADD:
            if event.order_id == 0:
                return EventError.INVALID_ORDER_ID, "ADD requires a non-zero order ID"
            if event.side not in (int(Side.BUY), int(Side.SELL)):
                return EventError.INVALID_SIDE, "ADD side must be BUY (0) or SELL (1)"
            for check in (
                positive("price", event.price),
                positive("quantity", event.quantity),
                unused_zero(
                    new_order_id=event.new_order_id,
                    execution_price=event.execution_price,
                    match_number=event.match_number,
                    event_flags=event.event_flags,
                ),
            ):
                if check:
                    return check

        elif event_type is EventType.EXECUTE:
            if event.order_id == 0:
                return EventError.INVALID_ORDER_ID, "EXECUTE requires a non-zero order ID"
            if event.quantity == 0:
                return EventError.INVALID_QUANTITY, "EXECUTE quantity must be non-zero"
            if event.match_number == 0:
                return EventError.INVALID_MATCH_NUMBER, "EXECUTE requires a non-zero Match Number"
            check = unused_zero(
                new_order_id=event.new_order_id,
                side=event.side,
                price=event.price,
                execution_price=event.execution_price,
            )
            if check:
                return check
            if event.event_flags != int(EventFlag.TRADE_STATS_UPDATE):
                return EventError.INVALID_EVENT_FLAGS, "EXECUTE requires TRADE_STATS_UPDATE=1 and PRINTABLE=0"

        elif event_type is EventType.EXECUTE_WITH_PRICE:
            if event.order_id == 0:
                return EventError.INVALID_ORDER_ID, "EXECUTE_WITH_PRICE requires a non-zero order ID"
            if event.quantity == 0:
                return EventError.INVALID_QUANTITY, "EXECUTE_WITH_PRICE quantity must be non-zero"
            if event.match_number == 0:
                return EventError.INVALID_MATCH_NUMBER, "EXECUTE_WITH_PRICE requires a non-zero Match Number"
            if event.execution_price == 0:
                return EventError.INVALID_PRICE, "EXECUTE_WITH_PRICE requires a non-zero execution price"
            check = unused_zero(
                new_order_id=event.new_order_id,
                side=event.side,
                price=event.price,
            )
            if check:
                return check
            if event.event_flags not in (0, int(EventFlag.PRINTABLE | EventFlag.TRADE_STATS_UPDATE)):
                return EventError.INVALID_EVENT_FLAGS, (
                    "EXECUTE_WITH_PRICE flags must be 0 for Printable=N or 0x03 for Printable=Y"
                )

        elif event_type is EventType.CANCEL:
            if event.order_id == 0:
                return EventError.INVALID_ORDER_ID, "CANCEL requires a non-zero order ID"
            if event.quantity == 0:
                return EventError.INVALID_QUANTITY, "CANCEL quantity must be non-zero"
            check = unused_zero(
                new_order_id=event.new_order_id,
                side=event.side,
                price=event.price,
                execution_price=event.execution_price,
                match_number=event.match_number,
                event_flags=event.event_flags,
            )
            if check:
                return check

        elif event_type is EventType.DELETE:
            if event.order_id == 0:
                return EventError.INVALID_ORDER_ID, "DELETE requires a non-zero order ID"
            check = unused_zero(
                new_order_id=event.new_order_id,
                side=event.side,
                price=event.price,
                quantity=event.quantity,
                execution_price=event.execution_price,
                match_number=event.match_number,
                event_flags=event.event_flags,
            )
            if check:
                return check

        elif event_type is EventType.REPLACE:
            if event.order_id == 0:
                return EventError.INVALID_ORDER_ID, "REPLACE requires a non-zero original order ID"
            if event.new_order_id == 0:
                return EventError.INVALID_NEW_ORDER_ID, "REPLACE requires a non-zero new order ID"
            if event.new_order_id == event.order_id:
                return EventError.INVALID_NEW_ORDER_ID, "Replacement must use a different order ID"
            if event.price == 0:
                return EventError.INVALID_PRICE, "REPLACE price must be non-zero"
            if event.quantity == 0:
                return EventError.INVALID_QUANTITY, "REPLACE quantity must be non-zero"
            check = unused_zero(
                side=event.side,
                execution_price=event.execution_price,
                match_number=event.match_number,
                event_flags=event.event_flags,
            )
            if check:
                return check

        return None

    def apply_event(self, event: object) -> EventResult:
        """Validate then apply one of the six initial displayed-book events."""
        if not self._book_valid:
            return self._result(
                EventStatus.BOOK_INVALID,
                event,
                EventError.BOOK_INVALID,
                "Book is invalid and requires reinitialization/recovery",
            )

        validation_error = self._validate_event(event)
        if validation_error is not None:
            error, message = validation_error
            return self._result(EventStatus.REJECTED, event, error, message)

        assert isinstance(event, NormalizedEvent)
        event_type = EventType(event.event_type)

        # Preflight semantic dependencies and true capacity before mutation.
        if event_type is EventType.ADD:
            if event.order_id in self._orders:
                return self._reject(event, EventError.DUPLICATE_ORDER_ID, "Order ID is already active")
            level_key = (Side(event.side), event.price)
            if len(self._orders) >= self.max_orders:
                return self._capacity_fault(
                    event, EventError.ORDER_CAPACITY_EXHAUSTED, "Configured active-order capacity exhausted"
                )
            if level_key not in self._price_levels and len(self._price_levels) >= self.max_price_levels:
                return self._capacity_fault(
                    event,
                    EventError.PRICE_LEVEL_CAPACITY_EXHAUSTED,
                    "Configured price-level capacity exhausted",
                )
            self._apply_add(event)

        elif event_type in (EventType.EXECUTE, EventType.EXECUTE_WITH_PRICE, EventType.CANCEL, EventType.DELETE):
            order = self._orders.get(event.order_id)
            if order is None:
                return self._reject(event, EventError.UNKNOWN_ORDER_ID, "Referenced order is not active")
            if event_type in (EventType.EXECUTE, EventType.EXECUTE_WITH_PRICE, EventType.CANCEL):
                if event.quantity > order.remaining_quantity:
                    return self._reject(
                        event,
                        EventError.QUANTITY_EXCEEDS_REMAINING,
                        "Event quantity exceeds the order's remaining quantity",
                    )
            self._apply_reduce_or_remove(event, order)

        elif event_type is EventType.REPLACE:
            old_order = self._orders.get(event.order_id)
            if old_order is None:
                return self._reject(event, EventError.UNKNOWN_ORDER_ID, "Original order is not active")
            if event.new_order_id in self._orders:
                return self._reject(event, EventError.DUPLICATE_ORDER_ID, "New order ID is already active")
            old_key = (old_order.side, old_order.price)
            target_key = (old_order.side, event.price)
            old_level_will_empty = len(self._price_levels[old_key].order_ids) == 1
            target_exists = target_key in self._price_levels
            needs_new_level = not target_exists and target_key != old_key
            if needs_new_level and len(self._price_levels) >= self.max_price_levels and not old_level_will_empty:
                return self._capacity_fault(
                    event,
                    EventError.PRICE_LEVEL_CAPACITY_EXHAUSTED,
                    "No destination price-level slot is available for REPLACE",
                )
            self._apply_replace(event, old_order)

        self.assert_invariants()
        return self._result(EventStatus.APPLIED, event, message=f"{event_type.name} applied")

    def _apply_add(self, event: NormalizedEvent) -> None:
        side = Side(event.side)
        key = (side, event.price)
        self._orders[event.order_id] = Order(event.order_id, side, event.price, event.quantity)
        self._price_levels.setdefault(key, _PriceLevel([])).order_ids.append(event.order_id)

    def _unlink_order(self, order: Order) -> None:
        key = (order.side, order.price)
        level = self._price_levels[key]
        level.order_ids.remove(order.order_id)
        del self._orders[order.order_id]
        if not level.order_ids:
            del self._price_levels[key]

    def _apply_reduce_or_remove(self, event: NormalizedEvent, order: Order) -> None:
        if event.event_type == int(EventType.DELETE):
            self._unlink_order(order)
            return

        remaining = order.remaining_quantity - event.quantity
        if remaining == 0:
            self._unlink_order(order)
        else:
            self._orders[order.order_id] = Order(
                order.order_id, order.side, order.price, remaining
            )

    def _apply_replace(self, event: NormalizedEvent, old_order: Order) -> None:
        old_key = (old_order.side, old_order.price)
        target_key = (old_order.side, event.price)
        old_level = self._price_levels[old_key]

        # Remove old identity and old FIFO membership. If price is unchanged,
        # retain the level object and append the replacement at its tail.
        old_level.order_ids.remove(old_order.order_id)
        del self._orders[old_order.order_id]
        if not old_level.order_ids and old_key != target_key:
            del self._price_levels[old_key]

        target_level = self._price_levels.setdefault(target_key, _PriceLevel([]))
        replacement = Order(
            event.new_order_id,
            old_order.side,
            event.price,
            event.quantity,
        )
        self._orders[replacement.order_id] = replacement
        target_level.order_ids.append(replacement.order_id)

    def get_order(self, order_id: int) -> Optional[Order]:
        return self._orders.get(order_id)

    def get_level(self, side: Side | int, price: int) -> Optional[PriceLevelSnapshot]:
        try:
            normalized_side = Side(side)
        except (ValueError, TypeError):
            return None
        level = self._price_levels.get((normalized_side, price))
        if level is None:
            return None
        aggregate = sum(self._orders[order_id].remaining_quantity for order_id in level.order_ids)
        return PriceLevelSnapshot(
            normalized_side,
            price,
            tuple(level.order_ids),
            aggregate,
            len(level.order_ids),
        )

    def get_best_bid(self) -> Optional[int]:
        bids = [price for side, price in self._price_levels if side is Side.BUY]
        return max(bids) if bids else None

    def get_best_ask(self) -> Optional[int]:
        asks = [price for side, price in self._price_levels if side is Side.SELL]
        return min(asks) if asks else None

    def get_spread(self) -> Optional[int]:
        bid = self.get_best_bid()
        ask = self.get_best_ask()
        return None if bid is None or ask is None else ask - bid

    def get_snapshot(self) -> dict:
        """Return a stable, JSON-serializable logical view of the entire book."""
        buy_prices = sorted(
            (price for side, price in self._price_levels if side is Side.BUY),
            reverse=True,
        )
        sell_prices = sorted(
            price for side, price in self._price_levels if side is Side.SELL
        )

        def level_snapshot(side: Side, price: int) -> dict:
            level = self.get_level(side, price)
            assert level is not None
            return {
                "side": int(side),
                "price": price,
                "order_ids": list(level.order_ids),
                "aggregate_quantity": level.aggregate_quantity,
                "order_count": level.order_count,
            }

        return {
            "book_valid": self._book_valid,
            "active_order_count": len(self._orders),
            "active_price_level_count": len(self._price_levels),
            "best_bid": self.get_best_bid(),
            "best_ask": self.get_best_ask(),
            "spread": self.get_spread(),
            "buy_levels": [level_snapshot(Side.BUY, price) for price in buy_prices],
            "sell_levels": [level_snapshot(Side.SELL, price) for price in sell_prices],
            "orders": [
                {
                    "order_id": order.order_id,
                    "side": int(order.side),
                    "price": order.price,
                    "remaining_quantity": order.remaining_quantity,
                }
                for order in sorted(self._orders.values(), key=lambda item: item.order_id)
            ],
        }

    def check_invariants(self) -> list[str]:
        from .invariants import check_book_invariants

        return check_book_invariants(self)

    def assert_invariants(self) -> None:
        violations = self.check_invariants()
        if violations:
            details = "\n".join(f"- {item}" for item in violations)
            raise AssertionError(f"Order-book invariant failure:\n{details}")

    @property
    def book_valid(self) -> bool:
        return self._book_valid

    @property
    def active_order_count(self) -> int:
        return len(self._orders)

    @property
    def active_price_level_count(self) -> int:
        return len(self._price_levels)

    def reset(self) -> None:
        self._orders.clear()
        self._price_levels.clear()
        self._book_valid = True
