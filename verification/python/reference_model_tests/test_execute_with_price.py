from __future__ import annotations

import unittest

from software.reference_engine import EventStatus, OrderBook, Side
from .common import add, execute_with_price


class TestExecuteWithPrice(unittest.TestCase):
    def test_execute_with_price_reduces_book(self):
        book = OrderBook()
        book.apply_event(add(1, Side.BUY, 2500, 500))
        result = book.apply_event(execute_with_price(1, 100))
        self.assertEqual(result.status, EventStatus.APPLIED)
        self.assertEqual(book.get_order(1).remaining_quantity, 400)
        self.assertEqual(book.get_level(Side.BUY, 2500).aggregate_quantity, 400)

    def test_execute_with_price_is_a_quantity_reduction(self):
        book = OrderBook()
        book.apply_event(add(1, Side.BUY, 2500, 500))
        result = book.apply_event(execute_with_price(1, 100))
        self.assertEqual(result.status, EventStatus.APPLIED)
        self.assertEqual(book.get_order(1).remaining_quantity, 400)

    def test_execute_with_price_does_not_change_resting_price(self):
        book = OrderBook()
        book.apply_event(add(1, Side.SELL, 2600, 500))
        book.apply_event(execute_with_price(1, 100))
        self.assertIsNone(book.get_level(Side.SELL, 2595))
        self.assertEqual(book.get_level(Side.SELL, 2600).aggregate_quantity, 400)

    def test_full_execution_removes_order(self):
        book = OrderBook()
        book.apply_event(add(1, Side.SELL, 2600, 100))
        book.apply_event(execute_with_price(1, 100))
        self.assertEqual(book.active_order_count, 0)
        self.assertEqual(book.active_price_level_count, 0)

    def test_statistics_only_fields_are_reserved_zero(self):
        from software.reference_engine import EventType, NormalizedEvent

        book = OrderBook()
        book.apply_event(add(1, Side.BUY, 2500, 500))
        before = book.get_snapshot()
        malformed_events = (
            NormalizedEvent(event_type=int(EventType.EXECUTE_WITH_PRICE), order_id=1,
                            quantity=100, execution_price=2495),
            NormalizedEvent(event_type=int(EventType.EXECUTE_WITH_PRICE), order_id=1,
                            quantity=100, match_number=9002),
            NormalizedEvent(event_type=int(EventType.EXECUTE_WITH_PRICE), order_id=1,
                            quantity=100, event_flags=1),
        )
        for malformed in malformed_events:
            with self.subTest(event=malformed):
                result = book.apply_event(malformed)
                self.assertEqual(result.error_code.value, "UNUSED_FIELD_NONZERO")
                self.assertEqual(book.get_snapshot(), before)

    def test_timestamp_must_fit_source_itch_width(self):
        from software.reference_engine import EventType, NormalizedEvent

        book = OrderBook()
        malformed = NormalizedEvent(
            event_type=int(EventType.ADD), order_id=2, side=int(Side.BUY),
            price=2500, quantity=10, exchange_timestamp=(1 << 48),
        )
        result = book.apply_event(malformed)
        self.assertEqual(result.error_code.value, "FIELD_OUT_OF_RANGE")
        self.assertEqual(book.active_order_count, 0)


if __name__ == "__main__":
    unittest.main()
