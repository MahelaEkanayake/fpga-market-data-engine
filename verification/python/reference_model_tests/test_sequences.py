from __future__ import annotations

import unittest

from software.reference_engine import EventError, EventStatus, NormalizedEvent, OrderBook, Side
from .common import add, cancel, delete, execute, execute_with_price, replace


class TestEventSequences(unittest.TestCase):
    def test_two_sided_book_lifecycle(self):
        book = OrderBook()
        events = [
            add(1001, Side.BUY, 2500, 500),
            add(1002, Side.BUY, 2500, 300),
            add(2001, Side.SELL, 2600, 400),
            add(2002, Side.SELL, 2650, 500),
            execute(1001, 100),
            cancel(2002, 200),
            replace(1002, 1102, 2510, 350),
            delete(2001),
            execute_with_price(1102, 50, 2505, True),
        ]
        for item in events:
            self.assertTrue(book.apply_event(item).accepted)
            self.assertEqual(book.check_invariants(), [])
        self.assertEqual(book.get_best_bid(), 2510)
        self.assertEqual(book.get_best_ask(), 2650)
        self.assertEqual(book.get_spread(), 140)
        self.assertEqual(book.active_order_count, 3)

    def test_rejected_event_preserves_entire_logical_snapshot(self):
        book = OrderBook()
        book.apply_event(add(1, Side.BUY, 2500, 100))
        before = book.get_snapshot()
        result = book.apply_event(cancel(1, 101))
        self.assertFalse(result.accepted)
        self.assertEqual(book.get_snapshot(), before)

    def test_fifo_survives_multiple_partial_updates(self):
        book = OrderBook()
        for oid in (1, 2, 3, 4):
            book.apply_event(add(oid, Side.SELL, 2600, 100))
        book.apply_event(cancel(2, 10))
        book.apply_event(execute(3, 20))
        book.apply_event(execute_with_price(1, 30, 2590, False))
        self.assertEqual(book.get_level(Side.SELL, 2600).order_ids, (1, 2, 3, 4))

    def test_replace_then_old_id_cannot_be_updated(self):
        book = OrderBook()
        book.apply_event(add(1, Side.BUY, 2500, 100))
        book.apply_event(replace(1, 2, 2500, 80))
        result = book.apply_event(cancel(1, 10))
        self.assertEqual(result.error_code.value, "UNKNOWN_ORDER_ID")
        self.assertEqual(book.get_order(2).remaining_quantity, 80)

    def test_trade_event_is_rejected_without_displayed_book_mutation(self):
        book = OrderBook()
        book.apply_event(add(1, Side.BUY, 2500, 100))
        before = book.get_snapshot()
        trade = NormalizedEvent(event_type=0x07, execution_price=2500, quantity=25,
                                match_number=9001, event_flags=0x02)
        result = book.apply_event(trade)
        self.assertEqual(result.status, EventStatus.REJECTED)
        self.assertEqual(result.error_code, EventError.INVALID_EVENT_TYPE)
        self.assertEqual(book.get_snapshot(), before)
        self.assertEqual(book.check_invariants(), [])

    def test_trade_reversal_is_rejected_without_displayed_book_mutation(self):
        book = OrderBook()
        book.apply_event(add(1, Side.SELL, 2600, 80))
        before = book.get_snapshot()
        reversal = NormalizedEvent(event_type=0x08, quantity=25, execution_price=2500,
                                   match_number=9001, event_flags=0x02)
        result = book.apply_event(reversal)
        self.assertEqual(result.status, EventStatus.REJECTED)
        self.assertEqual(result.error_code, EventError.INVALID_EVENT_TYPE)
        self.assertEqual(book.get_snapshot(), before)
        self.assertEqual(book.check_invariants(), [])


if __name__ == "__main__":
    unittest.main()
