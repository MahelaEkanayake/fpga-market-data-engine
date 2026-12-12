from __future__ import annotations

import unittest

from software.reference_engine import EventStatus, OrderBook, Side
from .common import add, execute


class TestExecute(unittest.TestCase):
    def setUp(self):
        self.book = OrderBook()
        for oid, qty in ((1, 500), (2, 300), (3, 400)):
            self.book.apply_event(add(oid, Side.BUY, 2500, qty))

    def test_partial_execute_preserves_fifo_and_updates_quantity(self):
        result = self.book.apply_event(execute(2, 100))
        self.assertEqual(result.status, EventStatus.APPLIED)
        self.assertEqual(self.book.get_level(Side.BUY, 2500).order_ids, (1, 2, 3))
        self.assertEqual(self.book.get_order(2).remaining_quantity, 200)
        self.assertEqual(self.book.get_level(Side.BUY, 2500).aggregate_quantity, 1100)

    def test_full_execute_removes_order(self):
        self.book.apply_event(execute(2, 300))
        self.assertIsNone(self.book.get_order(2))
        self.assertEqual(self.book.get_level(Side.BUY, 2500).order_ids, (1, 3))
        self.assertEqual(self.book.active_order_count, 2)

    def test_full_execute_of_only_order_removes_level(self):
        book = OrderBook()
        book.apply_event(add(1, Side.SELL, 2600, 100))
        book.apply_event(execute(1, 100))
        self.assertEqual(book.active_price_level_count, 0)
        self.assertIsNone(book.get_best_ask())

    def test_unknown_order_rejected_without_mutation(self):
        before = self.book.get_snapshot()
        result = self.book.apply_event(execute(999, 10))
        self.assertEqual(result.status, EventStatus.REJECTED)
        self.assertEqual(self.book.get_snapshot(), before)

    def test_execution_larger_than_remaining_rejected(self):
        before = self.book.get_snapshot()
        result = self.book.apply_event(execute(2, 301))
        self.assertEqual(result.error_code.value, "QUANTITY_EXCEEDS_REMAINING")
        self.assertEqual(self.book.get_snapshot(), before)


if __name__ == "__main__":
    unittest.main()
