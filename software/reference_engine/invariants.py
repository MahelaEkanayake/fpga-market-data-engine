"""Independent logical consistency checks for the Python order-book model."""
from __future__ import annotations

from typing import TYPE_CHECKING

from .events import Side

if TYPE_CHECKING:  # pragma: no cover - imported only for static analysis
    from .model import OrderBook


def check_book_invariants(book: "OrderBook") -> list[str]:
    """Return all detected invariant violations; never mutate or repair state."""
    errors: list[str] = []
    orders = book._orders
    levels = book._price_levels

    if len(orders) > book.max_orders:
        errors.append("INV-001 order capacity exceeded")
    if len(levels) > book.max_price_levels:
        errors.append("INV-002 price-level capacity exceeded")

    referenced: list[int] = []
    for order_id, order in orders.items():
        if order_id != order.order_id:
            errors.append(f"INV-003 dictionary key {order_id} disagrees with order ID {order.order_id}")
        if order_id <= 0:
            errors.append(f"INV-004 active order ID {order_id} is not positive")
        if order.remaining_quantity <= 0:
            errors.append(f"INV-005 order {order_id} has non-positive remaining quantity")
        if order.price <= 0:
            errors.append(f"INV-006 order {order_id} has non-positive display price")
        if order.side not in (Side.BUY, Side.SELL):
            errors.append(f"INV-007 order {order_id} has invalid side")

    for key, level in levels.items():
        if not isinstance(key, tuple) or len(key) != 2:
            errors.append(f"INV-008 malformed price-level key: {key!r}")
            continue
        side, price = key
        if side not in (Side.BUY, Side.SELL):
            errors.append(f"INV-009 price level {key!r} has invalid side")
        if not isinstance(price, int) or isinstance(price, bool) or price <= 0:
            errors.append(f"INV-010 price level {key!r} has invalid price")
        if not level.order_ids:
            errors.append(f"INV-011 empty price level exists: {key!r}")

        local_seen: set[int] = set()
        for order_id in level.order_ids:
            if order_id in local_seen:
                errors.append(f"INV-012 duplicate order {order_id} within price level {key!r}")
            local_seen.add(order_id)
            referenced.append(order_id)
            order = orders.get(order_id)
            if order is None:
                errors.append(f"INV-013 price level {key!r} references inactive order {order_id}")
            elif order.side != side or order.price != price:
                errors.append(f"INV-014 order {order_id} disagrees with containing price level {key!r}")

    if len(referenced) != len(set(referenced)):
        errors.append("INV-015 an order is referenced by more than one price-level queue")
    if set(referenced) != set(orders):
        missing = sorted(set(orders) - set(referenced))
        extra = sorted(set(referenced) - set(orders))
        errors.append(f"INV-016 order/price-level membership mismatch; missing={missing}, extra={extra}")

    expected_bid = max((p for s, p in levels if s is Side.BUY), default=None)
    expected_ask = min((p for s, p in levels if s is Side.SELL), default=None)
    if book.get_best_bid() != expected_bid:
        errors.append("INV-017 best bid does not match the highest active BUY price")
    if book.get_best_ask() != expected_ask:
        errors.append("INV-018 best ask does not match the lowest active SELL price")

    return errors
