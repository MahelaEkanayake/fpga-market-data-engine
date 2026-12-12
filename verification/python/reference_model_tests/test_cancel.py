from __future__ import annotations

import unittest

from software.reference_engine import EventStatus, OrderBook, Side
from .common import add, cancel


class TestCancel(unittest.TestCase):
    def setUp(self):
        self.book = OrderBook()
        for order_id, quantity in ((1, 500), (2, 300), (3, 400), (4, 200)):
            self.book.apply_event(add(order_id, Side.SELL, 2600, quantity))

    def test_partial_cancel_preserves_fifo_and_adjusts_aggregate(self):
        result = self.book.apply_event(cancel(2, 100))
        self.assertEqual(result.status, EventStatus.APPLIED)
        level = self.book.get_level(Side.SELL, 2600)
        self.assertEqual(level.order_ids, (1, 2, 3, 4))
        self.assertEqual(self.book.get_order(2).remaining_quantity, 200)
        self.assertEqual(level.aggregate_quantity, 1300)

    def test_full_cancel_removes_order_and_preserves_other_ordering(self):
        self.book.apply_event(cancel(2, 300))
        self.assertIsNone(self.book.get_order(2))
        self.assertEqual(self.book.get_level(Side.SELL, 2600).order_ids, (1, 3, 4))
        self.assertEqual(self.book.get_level(Side.SELL, 2600).aggregate_quantity, 1100)

    def test_cancel_last_order_removes_price_level(self):
        book = OrderBook()
        book.apply_event(add(1, Side.BUY, 2500, 100))
        book.apply_event(cancel(1, 100))
        self.assertIsNone(book.get_level(Side.BUY, 2500))
        self.assertEqual(book.active_price_level_count, 0)
        self.assertIsNone(book.get_best_bid())

    def test_unknown_order_rejected_without_mutation(self):
        before = self.book.get_snapshot()
        result = self.book.apply_event(cancel(999, 10))
        self.assertEqual(result.status, EventStatus.REJECTED)
        self.assertEqual(self.book.get_snapshot(), before)

    def test_excessive_cancel_rejected_without_mutation(self):
        before = self.book.get_snapshot()
        result = self.book.apply_event(cancel(2, 301))
        self.assertEqual(result.error_code.value, "QUANTITY_EXCEEDS_REMAINING")
        self.assertEqual(self.book.get_snapshot(), before)

    def test_zero_cancel_rejected(self):
        before = self.book.get_snapshot()
        result = self.book.apply_event(cancel(2, 0))
        self.assertEqual(result.error_code.value, "INVALID_QUANTITY")
        self.assertEqual(self.book.get_snapshot(), before)


if __name__ == "__main__":
    unittest.main()
