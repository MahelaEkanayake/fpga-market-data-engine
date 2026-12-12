from __future__ import annotations

import unittest

from software.reference_engine import EventStatus, OrderBook, Side
from .common import add, delete, event
from software.reference_engine import EventType


class TestDelete(unittest.TestCase):
    def test_delete_middle_order_unlinks_only_that_order(self):
        book = OrderBook()
        for oid, qty in ((1, 100), (2, 250), (3, 400), (4, 150)):
            book.apply_event(add(oid, Side.SELL, 2600, qty))
        result = book.apply_event(delete(3))
        self.assertEqual(result.status, EventStatus.APPLIED)
        level = book.get_level(Side.SELL, 2600)
        self.assertEqual(level.order_ids, (1, 2, 4))
        self.assertEqual(level.aggregate_quantity, 500)
        self.assertIsNone(book.get_order(3))

    def test_delete_only_order_removes_level(self):
        book = OrderBook()
        book.apply_event(add(1, Side.BUY, 2500, 100))
        book.apply_event(delete(1))
        self.assertEqual(book.active_order_count, 0)
        self.assertEqual(book.active_price_level_count, 0)

    def test_unknown_delete_rejected_atomically(self):
        book = OrderBook()
        book.apply_event(add(1, Side.BUY, 2500, 100))
        before = book.get_snapshot()
        result = book.apply_event(delete(99))
        self.assertEqual(result.status, EventStatus.REJECTED)
        self.assertEqual(book.get_snapshot(), before)

    def test_delete_requires_zero_quantity(self):
        book = OrderBook()
        book.apply_event(add(1, Side.BUY, 2500, 100))
        bad = event(EventType.DELETE, order_id=1, quantity=1)
        before = book.get_snapshot()
        result = book.apply_event(bad)
        self.assertEqual(result.error_code.value, "UNUSED_FIELD_NONZERO")
        self.assertEqual(book.get_snapshot(), before)


if __name__ == "__main__":
    unittest.main()
