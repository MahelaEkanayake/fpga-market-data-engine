from __future__ import annotations

import unittest

from software.reference_engine import EventStatus, OrderBook, Side
from .common import add, replace


class TestReplace(unittest.TestCase):
    def test_same_price_replacement_moves_to_fifo_tail(self):
        book = OrderBook()
        for oid, qty in ((1, 100), (2, 200), (3, 300), (4, 400)):
            book.apply_event(add(oid, Side.SELL, 2600, qty))
        book.apply_event(replace(2, 22, 2600, 350))
        level = book.get_level(Side.SELL, 2600)
        self.assertEqual(level.order_ids, (1, 3, 4, 22))
        self.assertEqual(level.aggregate_quantity, 1150)
        self.assertIsNone(book.get_order(2))
        self.assertEqual(book.get_order(22).side, Side.SELL)

    def test_replacement_moves_to_existing_price_level_tail(self):
        book = OrderBook()
        book.apply_event(add(1, Side.SELL, 2600, 100))
        book.apply_event(add(2, Side.SELL, 2600, 200))
        book.apply_event(add(3, Side.SELL, 2650, 400))
        book.apply_event(add(4, Side.SELL, 2650, 500))
        book.apply_event(replace(2, 22, 2650, 350))
        self.assertEqual(book.get_level(Side.SELL, 2600).order_ids, (1,))
        self.assertEqual(book.get_level(Side.SELL, 2600).aggregate_quantity, 100)
        self.assertEqual(book.get_level(Side.SELL, 2650).order_ids, (3, 4, 22))
        self.assertEqual(book.get_level(Side.SELL, 2650).aggregate_quantity, 1250)

    def test_replacement_creates_new_level_and_removes_empty_old_level(self):
        book = OrderBook()
        book.apply_event(add(1, Side.BUY, 2500, 100))
        book.apply_event(replace(1, 2, 2450, 150))
        self.assertIsNone(book.get_level(Side.BUY, 2500))
        self.assertEqual(book.get_level(Side.BUY, 2450).order_ids, (2,))
        self.assertEqual(book.get_best_bid(), 2450)

    def test_unknown_old_id_rejected_atomically(self):
        book = OrderBook()
        book.apply_event(add(1, Side.BUY, 2500, 100))
        before = book.get_snapshot()
        result = book.apply_event(replace(99, 22, 2450, 150))
        self.assertEqual(result.status, EventStatus.REJECTED)
        self.assertEqual(book.get_snapshot(), before)

    def test_duplicate_new_id_rejected_atomically(self):
        book = OrderBook()
        book.apply_event(add(1, Side.BUY, 2500, 100))
        book.apply_event(add(2, Side.SELL, 2600, 100))
        before = book.get_snapshot()
        result = book.apply_event(replace(1, 2, 2450, 150))
        self.assertEqual(result.status, EventStatus.REJECTED)
        self.assertEqual(book.get_snapshot(), before)

    def test_replacement_works_at_full_order_capacity(self):
        book = OrderBook(max_orders=2, max_price_levels=2)
        book.apply_event(add(1, Side.BUY, 2500, 100))
        book.apply_event(add(2, Side.SELL, 2600, 100))
        result = book.apply_event(replace(1, 3, 2450, 50))
        self.assertEqual(result.status, EventStatus.APPLIED)
        self.assertEqual(book.active_order_count, 2)

    def test_old_level_slot_can_be_reused_when_full(self):
        book = OrderBook(max_orders=3, max_price_levels=1)
        book.apply_event(add(1, Side.BUY, 2500, 100))
        result = book.apply_event(replace(1, 2, 2450, 80))
        self.assertEqual(result.status, EventStatus.APPLIED)
        self.assertEqual(book.active_price_level_count, 1)
        self.assertEqual(book.get_best_bid(), 2450)

    def test_level_capacity_fault_when_old_level_will_remain(self):
        book = OrderBook(max_orders=4, max_price_levels=1)
        book.apply_event(add(1, Side.BUY, 2500, 100))
        book.apply_event(add(2, Side.BUY, 2500, 100))
        before = book.get_snapshot()
        result = book.apply_event(replace(1, 3, 2450, 80))
        self.assertEqual(result.status, EventStatus.CAPACITY_FAULT)
        self.assertFalse(book.book_valid)
        after = book.get_snapshot()
        before["book_valid"] = False
        self.assertEqual(after, before)


if __name__ == "__main__":
    unittest.main()
