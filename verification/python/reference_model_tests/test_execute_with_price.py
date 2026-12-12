from __future__ import annotations

import unittest

from software.reference_engine import EventStatus, OrderBook, Side
from .common import add, execute_with_price


class TestExecuteWithPrice(unittest.TestCase):
    def test_printable_y_reduces_book(self):
        book = OrderBook()
        book.apply_event(add(1, Side.BUY, 2500, 500))
        result = book.apply_event(execute_with_price(1, 100, 2495, True))
        self.assertEqual(result.status, EventStatus.APPLIED)
        self.assertEqual(book.get_order(1).remaining_quantity, 400)
        self.assertEqual(book.get_level(Side.BUY, 2500).aggregate_quantity, 400)

    def test_printable_n_also_reduces_book(self):
        book = OrderBook()
        book.apply_event(add(1, Side.BUY, 2500, 500))
        result = book.apply_event(execute_with_price(1, 100, 2495, False))
        self.assertEqual(result.status, EventStatus.APPLIED)
        self.assertEqual(book.get_order(1).remaining_quantity, 400)

    def test_execution_price_does_not_change_resting_price(self):
        book = OrderBook()
        book.apply_event(add(1, Side.SELL, 2600, 500))
        book.apply_event(execute_with_price(1, 100, 2595, True))
        self.assertIsNone(book.get_level(Side.SELL, 2595))
        self.assertEqual(book.get_level(Side.SELL, 2600).aggregate_quantity, 400)

    def test_full_execution_removes_order(self):
        book = OrderBook()
        book.apply_event(add(1, Side.SELL, 2600, 100))
        book.apply_event(execute_with_price(1, 100, 2600, False))
        self.assertEqual(book.active_order_count, 0)
        self.assertEqual(book.active_price_level_count, 0)

    def test_inconsistent_printable_flags_rejected(self):
        book = OrderBook()
        book.apply_event(add(1, Side.BUY, 2500, 500))
        # Construct a malformed Printable=Y event with the required stats bit
        # missing, to verify strict event-flag validation.
        from software.reference_engine import EventType, NormalizedEvent
        malformed = NormalizedEvent(
            event_type=int(EventType.EXECUTE_WITH_PRICE), order_id=1, quantity=100,
            execution_price=2495, match_number=9002, event_flags=1,
        )
        before = book.get_snapshot()
        result = book.apply_event(malformed)
        self.assertEqual(result.error_code.value, "INVALID_EVENT_FLAGS")
        self.assertEqual(book.get_snapshot(), before)


if __name__ == "__main__":
    unittest.main()
