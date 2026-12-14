from __future__ import annotations

import unittest

from software.reference_engine import OrderBook, Side
from .common import add


class TestBookState(unittest.TestCase):
    def test_empty_book(self):
        book = OrderBook()
        snapshot = book.get_snapshot()
        self.assertTrue(snapshot["book_valid"])
        self.assertEqual(snapshot["active_order_count"], 0)
        self.assertEqual(snapshot["active_price_level_count"], 0)
        self.assertIsNone(snapshot["best_bid"])
        self.assertIsNone(snapshot["best_ask"])
        self.assertIsNone(snapshot["spread"])
        self.assertEqual(book.check_invariants(), [])

    def test_derived_aggregates_and_sorted_levels(self):
        book = OrderBook()
        for item in (
            add(10, Side.BUY, 2500, 100),
            add(11, Side.BUY, 2550, 200),
            add(12, Side.BUY, 2500, 300),
            add(20, Side.SELL, 2600, 400),
            add(21, Side.SELL, 2650, 500),
        ):
            self.assertTrue(book.apply_event(item).accepted)
        snapshot = book.get_snapshot()
        self.assertEqual([x["price"] for x in snapshot["buy_levels"]], [2550, 2500])
        self.assertEqual([x["price"] for x in snapshot["sell_levels"]], [2600, 2650])
        level = book.get_level(Side.BUY, 2500)
        self.assertIsNotNone(level)
        self.assertEqual(level.order_ids, (10, 12))
        self.assertEqual(level.aggregate_quantity, 400)
        self.assertEqual(level.order_count, 2)
        self.assertEqual(book.get_best_bid(), 2550)
        self.assertEqual(book.get_best_ask(), 2600)
        self.assertEqual(book.get_spread(), 50)

    def test_one_side_can_be_empty(self):
        book = OrderBook()
        book.apply_event(add(1, Side.BUY, 2500, 10))
        self.assertIsNone(book.get_best_ask())
        self.assertIsNone(book.get_spread())

    def test_snapshot_is_deterministic(self):
        book = OrderBook()
        book.apply_event(add(9, Side.SELL, 2600, 40))
        book.apply_event(add(2, Side.BUY, 2500, 30))
        self.assertEqual(book.get_snapshot(), book.get_snapshot())
        ids = [row["order_id"] for row in book.get_snapshot()["orders"]]
        self.assertEqual(ids, [2, 9])

    def test_reset_clears_state_and_restores_validity(self):
        book = OrderBook()
        book.apply_event(add(1, Side.BUY, 2500, 10))
        book.reset()
        self.assertEqual(book.active_order_count, 0)
        self.assertEqual(book.active_price_level_count, 0)
        self.assertTrue(book.book_valid)
        self.assertEqual(book.check_invariants(), [])

    def test_expected_session_configuration(self):
        book = OrderBook(expected_session_id=7)
        accepted = book.apply_event(add(1, Side.BUY, 2500, 10, session_id=7))
        self.assertTrue(accepted.accepted)
        self.assertEqual(accepted.feed_sequence_number, 1)
        before = book.get_snapshot()

        for session_id in (6, 8):
            result = book.apply_event(
                add(100 + session_id, Side.SELL, 2600, 10, session_id=session_id)
            )
            self.assertEqual(result.error_code.value, "SESSION_MISMATCH")
            self.assertEqual(book.get_snapshot(), before)
            self.assertTrue(book.book_valid)

        # With no configured expected session, the model does not enforce an
        # active-epoch equality rule; the caller must configure one explicitly.
        unconfigured = OrderBook()
        self.assertTrue(unconfigured.apply_event(
            add(2, Side.BUY, 2501, 10, session_id=8)
        ).accepted)


if __name__ == "__main__":
    unittest.main()
