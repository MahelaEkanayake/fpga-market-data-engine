"""Independent logical consistency checks for the Python order-book model.

The checker is deliberately defensive: damaged private structures should be
reported as invariant violations rather than causing the checker itself to
raise an exception.  It never repairs or mutates the book.
"""
from __future__ import annotations

from typing import TYPE_CHECKING, Any

from .events import Side

if TYPE_CHECKING:  # pragma: no cover - imported only for static analysis
    from .model import OrderBook

_U32_MAX = (1 << 32) - 1
_U64_MAX = (1 << 64) - 1


def _is_integer(value: Any) -> bool:
    """Return true for Python integers and IntEnums, but not bool."""
    return isinstance(value, int) and not isinstance(value, bool)


def _is_unsigned(value: Any, maximum: int, *, positive: bool = False) -> bool:
    if not _is_integer(value):
        return False
    return (1 if positive else 0) <= value <= maximum


def _is_side(value: Any) -> bool:
    return _is_integer(value) and value in (int(Side.BUY), int(Side.SELL))


def check_book_invariants(book: "OrderBook") -> list[str]:
    """Return all detected invariant violations without mutating or repairing state.

    INV-001..INV-018 cover capacity, order/level membership, field validity,
    FIFO references and derived best-price values.  INV-019 and INV-020 cover
    malformed order records and malformed FIFO queue structures respectively.
    """
    errors: list[str] = []
    orders = book._orders
    levels = book._price_levels

    if len(orders) > book.max_orders:
        errors.append("INV-001 order capacity exceeded")
    if len(levels) > book.max_price_levels:
        errors.append("INV-002 price-level capacity exceeded")

    for order_id, order in orders.items():
        required_attributes = ("order_id", "side", "price", "remaining_quantity")
        if not all(hasattr(order, name) for name in required_attributes):
            errors.append(f"INV-019 malformed order record at key {order_id!r}")
            continue

        if not _is_unsigned(order.order_id, _U64_MAX, positive=True) or order_id != order.order_id:
            errors.append(
                f"INV-003 dictionary key {order_id!r} disagrees with or is invalid for order ID {order.order_id!r}"
            )
        if not _is_unsigned(order_id, _U64_MAX, positive=True):
            errors.append(f"INV-004 active order dictionary key {order_id!r} is not a positive uint64")
        if not _is_unsigned(order.remaining_quantity, _U32_MAX, positive=True):
            errors.append(f"INV-005 order {order_id!r} has invalid remaining quantity")
        if not _is_unsigned(order.price, _U32_MAX, positive=True):
            errors.append(f"INV-006 order {order_id!r} has invalid display price")
        if not _is_side(order.side):
            errors.append(f"INV-007 order {order_id!r} has invalid side")

    referenced: list[int] = []
    valid_level_keys: list[tuple[int, int]] = []

    for key, level in levels.items():
        if not isinstance(key, tuple) or len(key) != 2:
            errors.append(f"INV-008 malformed price-level key: {key!r}")
            continue

        side, price = key
        side_valid = _is_side(side)
        price_valid = _is_unsigned(price, _U32_MAX, positive=True)
        if not side_valid:
            errors.append(f"INV-009 price level {key!r} has invalid side")
        if not price_valid:
            errors.append(f"INV-010 price level {key!r} has invalid price")
        if side_valid and price_valid:
            valid_level_keys.append((int(side), price))

        order_ids = getattr(level, "order_ids", None)
        if not isinstance(order_ids, list):
            errors.append(f"INV-020 malformed FIFO queue at price level {key!r}")
            continue
        if not order_ids:
            errors.append(f"INV-011 empty price level exists: {key!r}")

        local_seen: set[int] = set()
        for order_id in order_ids:
            if not _is_unsigned(order_id, _U64_MAX, positive=True):
                errors.append(f"INV-020 invalid order reference {order_id!r} in FIFO queue {key!r}")
                continue
            if order_id in local_seen:
                errors.append(f"INV-012 duplicate order {order_id} within price level {key!r}")
            local_seen.add(order_id)
            referenced.append(order_id)
            order = orders.get(order_id)
            if order is None:
                errors.append(f"INV-013 price level {key!r} references inactive order {order_id}")
            elif all(hasattr(order, name) for name in ("side", "price")):
                if order.side != side or order.price != price:
                    errors.append(f"INV-014 order {order_id} disagrees with containing price level {key!r}")

    if len(referenced) != len(set(referenced)):
        errors.append("INV-015 an order is referenced by more than one price-level queue")
    if set(referenced) != set(orders):
        missing = sorted(
            item for item in set(orders)
            if _is_unsigned(item, _U64_MAX, positive=True) and item not in set(referenced)
        )
        extra = sorted(set(referenced) - set(orders))
        errors.append(f"INV-016 order/price-level membership mismatch; missing={missing}, extra={extra}")

    bids = [price for side, price in valid_level_keys if side == int(Side.BUY)]
    asks = [price for side, price in valid_level_keys if side == int(Side.SELL)]
    expected_bid = max(bids, default=None)
    expected_ask = min(asks, default=None)

    try:
        actual_bid = book.get_best_bid()
    except (AttributeError, TypeError, ValueError):
        actual_bid = object()
    if actual_bid != expected_bid:
        errors.append("INV-017 best bid does not match the highest valid active BUY price")

    try:
        actual_ask = book.get_best_ask()
    except (AttributeError, TypeError, ValueError):
        actual_ask = object()
    if actual_ask != expected_ask:
        errors.append("INV-018 best ask does not match the lowest valid active SELL price")

    return errors
