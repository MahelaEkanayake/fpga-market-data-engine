from __future__ import annotations

import unittest

from software.reference_engine import EventStatus, EventType, NormalizedEvent, OrderBook, Side
from .common import add, event


class TestAdd(unittest.TestCase):
    def test_add_buy_and_sell(self):
        book = OrderBook()
        self.assertEqual(book.apply_event(add(1, Side.BUY, 2500, 100)).status, EventStatus.APPLIED)
        self.assertEqual(book.apply_event(add(2, Side.SELL, 2600, 200)).status, EventStatus.APPLIED)
        self.assertEqual(book.active_order_count, 2)
        self.assertEqual(book.get_spread(), 100)

    def test_same_price_add_appends_fifo(self):
        book = OrderBook()
        book.apply_event(add(1, Side.BUY, 2500, 100))
        book.apply_event(add(2, Side.BUY, 2500, 200))
        self.assertEqual(book.get_level(Side.BUY, 2500).order_ids, (1, 2))

    def test_same_price_opposite_sides_are_distinct_levels(self):
        book = OrderBook()
        book.apply_event(add(1, Side.BUY, 2500, 100))
        book.apply_event(add(2, Side.SELL, 2500, 200))
        self.assertEqual(book.active_price_level_count, 2)
        self.assertEqual(book.get_level(Side.BUY, 2500).order_ids, (1,))
        self.assertEqual(book.get_level(Side.SELL, 2500).order_ids, (2,))

    def test_duplicate_active_order_id_rejected_atomically(self):
        book = OrderBook()
        book.apply_event(add(1, Side.BUY, 2500, 100))
        before = book.get_snapshot()
        result = book.apply_event(add(1, Side.SELL, 2600, 50))
        self.assertEqual(result.status, EventStatus.REJECTED)
        self.assertEqual(result.error_code.value, "DUPLICATE_ORDER_ID")
        self.assertEqual(book.get_snapshot(), before)

    def test_zero_quantity_rejected(self):
        book = OrderBook()
        result = book.apply_event(add(1, Side.BUY, 2500, 0))
        self.assertEqual(result.status, EventStatus.REJECTED)
        self.assertEqual(book.active_order_count, 0)

    def test_zero_price_rejected(self):
        book = OrderBook()
        result = book.apply_event(add(1, Side.BUY, 0, 10))
        self.assertEqual(result.error_code.value, "INVALID_PRICE")

    def test_nonzero_unused_field_rejected(self):
        book = OrderBook()
        result = book.apply_event(add(1, Side.BUY, 2500, 10, execution_price=1))
        self.assertEqual(result.error_code.value, "UNUSED_FIELD_NONZERO")

    def test_invalid_side_rejected(self):
        book = OrderBook()
        bad = event(EventType.ADD, order_id=1, side=2, price=2500, quantity=10)
        result = book.apply_event(bad)
        self.assertEqual(result.error_code.value, "FIELD_OUT_OF_RANGE")

    def test_boolean_field_rejected(self):
        book = OrderBook()
        bad = NormalizedEvent(event_type=int(EventType.ADD), order_id=True, side=0, price=2500, quantity=10)
        result = book.apply_event(bad)
        self.assertEqual(result.error_code.value, "INVALID_FIELD_TYPE")

    def test_order_capacity_fault_invalidates_book(self):
        book = OrderBook(max_orders=1, max_price_levels=2)
        book.apply_event(add(1, Side.BUY, 2500, 10))
        result = book.apply_event(add(2, Side.BUY, 2510, 10))
        self.assertEqual(result.status, EventStatus.CAPACITY_FAULT)
        self.assertFalse(book.book_valid)
        self.assertEqual(book.active_order_count, 1)

    def test_price_level_capacity_fault_invalidates_book(self):
        book = OrderBook(max_orders=4, max_price_levels=1)
        book.apply_event(add(1, Side.BUY, 2500, 10))
        result = book.apply_event(add(2, Side.BUY, 2510, 10))
        self.assertEqual(result.status, EventStatus.CAPACITY_FAULT)
        self.assertFalse(book.book_valid)
        self.assertEqual(book.active_price_level_count, 1)

    def test_invalid_book_rejects_subsequent_events_until_reset(self):
        book = OrderBook(max_orders=1, max_price_levels=1)
        book.apply_event(add(1, Side.BUY, 2500, 10))
        book.apply_event(add(2, Side.BUY, 2510, 10))  # Capacity fault.
        result = book.apply_event(add(3, Side.SELL, 2600, 10))
        self.assertEqual(result.status, EventStatus.BOOK_INVALID)
        book.reset()
        self.assertTrue(book.apply_event(add(3, Side.SELL, 2600, 10)).accepted)


if __name__ == "__main__":
    unittest.main()
