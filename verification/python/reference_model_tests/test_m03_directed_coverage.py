from __future__ import annotations

import unittest
from dataclasses import replace as dataclass_replace

from software.reference_engine import (
    EventError,
    EventStatus,
    EventType,
    NormalizedEvent,
    OrderBook,
    Side,
)
from .common import add, cancel, delete, event, execute, replace


class TestM03DirectedCoverage(unittest.TestCase):
    def test_add_accepts_maximum_model_field_boundaries(self):
        book = OrderBook()
        maximum_order = (1 << 64) - 1
        maximum_u32 = (1 << 32) - 1
        maximum_sequence = (1 << 64) - 1
        maximum_timestamp = (1 << 48) - 1
        candidate = NormalizedEvent(
            event_type=int(EventType.ADD),
            order_id=maximum_order,
            side=int(Side.BUY),
            price=maximum_u32,
            quantity=maximum_u32,
            feed_sequence_number=maximum_sequence,
            exchange_timestamp=maximum_timestamp,
            session_id=maximum_u32,
        )
        result = book.apply_event(candidate)
        self.assertEqual(result.status, EventStatus.APPLIED)
        self.assertEqual(book.get_order(maximum_order).remaining_quantity, maximum_u32)
        self.assertEqual(book.get_best_bid(), maximum_u32)
        self.assertEqual(book.check_invariants(), [])

    def test_add_rejects_model_field_underflow_and_overflow_atomically(self):
        base = event(
            EventType.ADD,
            order_id=1,
            side=int(Side.BUY),
            price=2500,
            quantity=100,
        )
        invalid_overrides = (
            {"order_id": -1},
            {"order_id": 1 << 64},
            {"price": -1},
            {"price": 1 << 32},
            {"quantity": -1},
            {"quantity": 1 << 32},
            {"feed_sequence_number": -1},
            {"feed_sequence_number": 1 << 64},
            {"exchange_timestamp": 1 << 48},
            {"session_id": 1 << 32},
        )
        for override in invalid_overrides:
            with self.subTest(override=override):
                book = OrderBook()
                candidate = dataclass_replace(base, **override)
                before = book.get_snapshot()
                result = book.apply_event(candidate)
                self.assertEqual(result.status, EventStatus.REJECTED)
                self.assertEqual(result.error_code, EventError.FIELD_OUT_OF_RANGE)
                self.assertEqual(book.get_snapshot(), before)

    def test_fifo_head_tail_delete_and_tail_cancel_preserve_survivor_order(self):
        book = OrderBook()
        for order_id, quantity in ((1, 10), (2, 20), (3, 30), (4, 40), (5, 50)):
            self.assertTrue(book.apply_event(add(order_id, Side.SELL, 2600, quantity)).accepted)

        head_result = book.apply_event(delete(1))
        self.assertEqual(head_result.status, EventStatus.APPLIED)
        self.assertEqual(book.get_level(Side.SELL, 2600).order_ids, (2, 3, 4, 5))

        tail_delete_result = book.apply_event(delete(5))
        self.assertEqual(tail_delete_result.status, EventStatus.APPLIED)
        self.assertEqual(book.get_level(Side.SELL, 2600).order_ids, (2, 3, 4))

        tail_cancel_result = book.apply_event(cancel(4, 40))
        self.assertEqual(tail_cancel_result.status, EventStatus.APPLIED)
        level = book.get_level(Side.SELL, 2600)
        self.assertEqual(level.order_ids, (2, 3))
        self.assertEqual(level.aggregate_quantity, 50)
        self.assertEqual(book.check_invariants(), [])

    def test_sorted_level_insertions_and_best_price_promotion(self):
        book = OrderBook()
        # Deliberately insert prices out of order to exercise head, middle and
        # tail insertion positions in the derived sorted views on both sides.
        for order_id, price in ((1, 200), (2, 100), (3, 300), (4, 250)):
            self.assertTrue(book.apply_event(add(order_id, Side.BUY, price, 10)).accepted)
        for order_id, price in ((11, 500), (12, 600), (13, 400), (14, 450)):
            self.assertTrue(book.apply_event(add(order_id, Side.SELL, price, 10)).accepted)

        snapshot = book.get_snapshot()
        self.assertEqual([level["price"] for level in snapshot["buy_levels"]], [300, 250, 200, 100])
        self.assertEqual([level["price"] for level in snapshot["sell_levels"]], [400, 450, 500, 600])
        self.assertEqual((book.get_best_bid(), book.get_best_ask(), book.get_spread()), (300, 400, 100))

        self.assertTrue(book.apply_event(delete(3)).accepted)
        self.assertTrue(book.apply_event(cancel(13, 10)).accepted)
        promoted = book.get_snapshot()
        self.assertEqual([level["price"] for level in promoted["buy_levels"]], [250, 200, 100])
        self.assertEqual([level["price"] for level in promoted["sell_levels"]], [450, 500, 600])
        self.assertEqual((promoted["best_bid"], promoted["best_ask"], promoted["spread"]), (250, 450, 200))
        self.assertEqual(book.check_invariants(), [])

    def test_crossed_book_reports_negative_logical_spread(self):
        book = OrderBook()
        self.assertTrue(book.apply_event(add(1, Side.BUY, 2600, 10)).accepted)
        self.assertTrue(book.apply_event(add(2, Side.SELL, 2500, 20)).accepted)

        snapshot = book.get_snapshot()
        self.assertEqual(snapshot["best_bid"], 2600)
        self.assertEqual(snapshot["best_ask"], 2500)
        self.assertEqual(snapshot["spread"], -100)
        self.assertEqual(book.check_invariants(), [])

    def test_invalid_replace_fields_are_rejected_without_mutation(self):
        invalid_cases = (
            ("zero_new_id", {"new_order_id": 0}, EventError.INVALID_NEW_ORDER_ID),
            ("same_new_id", {"new_order_id": 1}, EventError.INVALID_NEW_ORDER_ID),
            ("zero_price", {"price": 0}, EventError.INVALID_PRICE),
            ("zero_quantity", {"quantity": 0}, EventError.INVALID_QUANTITY),
            ("unused_side", {"side": int(Side.SELL)}, EventError.UNUSED_FIELD_NONZERO),
            ("new_id_overflow", {"new_order_id": 1 << 64}, EventError.FIELD_OUT_OF_RANGE),
        )
        for case_name, changes, expected_error in invalid_cases:
            with self.subTest(case=case_name):
                book = OrderBook()
                self.assertTrue(book.apply_event(add(1, Side.BUY, 2500, 100)).accepted)
                candidate = dataclass_replace(replace(1, 2, 2450, 50), **changes)
                before = book.get_snapshot()
                result = book.apply_event(candidate)
                self.assertEqual(result.status, EventStatus.REJECTED)
                self.assertEqual(result.error_code, expected_error)
                self.assertEqual(book.get_snapshot(), before)

    def test_all_unsupported_unsigned_8_bit_event_codes_rejected_atomically(self):
        book = OrderBook()
        self.assertTrue(book.apply_event(add(1, Side.BUY, 2500, 100)).accepted)
        before = book.get_snapshot()
        supported = {int(item) for item in EventType}
        unsupported_codes = [code for code in range(256) if code not in supported]
        self.assertEqual(len(unsupported_codes), 250)

        for code in unsupported_codes:
            with self.subTest(event_type=code):
                result = book.apply_event(NormalizedEvent(event_type=code))
                self.assertEqual(result.status, EventStatus.REJECTED)
                self.assertEqual(result.error_code, EventError.INVALID_EVENT_TYPE)
                self.assertEqual(book.get_snapshot(), before)
        self.assertEqual(book.check_invariants(), [])

    def test_complete_snapshot_checkpoint_after_every_event(self):
        book = OrderBook()
        sequence = (
            add(1, Side.BUY, 2500, 100),
            add(2, Side.BUY, 2500, 50),
            add(3, Side.SELL, 2600, 80),
            cancel(1, 25),
            execute(2, 50),
            replace(1, 4, 2510, 60),
            delete(3),
        )

        def level(side: Side, price: int, order_ids: list[int], quantity: int) -> dict:
            return {
                "side": int(side),
                "price": price,
                "order_ids": order_ids,
                "aggregate_quantity": quantity,
                "order_count": len(order_ids),
            }

        def order(order_id: int, side: Side, price: int, quantity: int) -> dict:
            return {
                "order_id": order_id,
                "side": int(side),
                "price": price,
                "remaining_quantity": quantity,
            }

        expected_snapshots = (
            {
                "book_valid": True, "active_order_count": 1, "active_price_level_count": 1,
                "best_bid": 2500, "best_ask": None, "spread": None,
                "buy_levels": [level(Side.BUY, 2500, [1], 100)], "sell_levels": [],
                "orders": [order(1, Side.BUY, 2500, 100)],
            },
            {
                "book_valid": True, "active_order_count": 2, "active_price_level_count": 1,
                "best_bid": 2500, "best_ask": None, "spread": None,
                "buy_levels": [level(Side.BUY, 2500, [1, 2], 150)], "sell_levels": [],
                "orders": [order(1, Side.BUY, 2500, 100), order(2, Side.BUY, 2500, 50)],
            },
            {
                "book_valid": True, "active_order_count": 3, "active_price_level_count": 2,
                "best_bid": 2500, "best_ask": 2600, "spread": 100,
                "buy_levels": [level(Side.BUY, 2500, [1, 2], 150)],
                "sell_levels": [level(Side.SELL, 2600, [3], 80)],
                "orders": [order(1, Side.BUY, 2500, 100), order(2, Side.BUY, 2500, 50), order(3, Side.SELL, 2600, 80)],
            },
            {
                "book_valid": True, "active_order_count": 3, "active_price_level_count": 2,
                "best_bid": 2500, "best_ask": 2600, "spread": 100,
                "buy_levels": [level(Side.BUY, 2500, [1, 2], 125)],
                "sell_levels": [level(Side.SELL, 2600, [3], 80)],
                "orders": [order(1, Side.BUY, 2500, 75), order(2, Side.BUY, 2500, 50), order(3, Side.SELL, 2600, 80)],
            },
            {
                "book_valid": True, "active_order_count": 2, "active_price_level_count": 2,
                "best_bid": 2500, "best_ask": 2600, "spread": 100,
                "buy_levels": [level(Side.BUY, 2500, [1], 75)],
                "sell_levels": [level(Side.SELL, 2600, [3], 80)],
                "orders": [order(1, Side.BUY, 2500, 75), order(3, Side.SELL, 2600, 80)],
            },
            {
                "book_valid": True, "active_order_count": 2, "active_price_level_count": 2,
                "best_bid": 2510, "best_ask": 2600, "spread": 90,
                "buy_levels": [level(Side.BUY, 2510, [4], 60)],
                "sell_levels": [level(Side.SELL, 2600, [3], 80)],
                "orders": [order(3, Side.SELL, 2600, 80), order(4, Side.BUY, 2510, 60)],
            },
            {
                "book_valid": True, "active_order_count": 1, "active_price_level_count": 1,
                "best_bid": 2510, "best_ask": None, "spread": None,
                "buy_levels": [level(Side.BUY, 2510, [4], 60)], "sell_levels": [],
                "orders": [order(4, Side.BUY, 2510, 60)],
            },
        )

        for index, (candidate, expected) in enumerate(zip(sequence, expected_snapshots), start=1):
            with self.subTest(checkpoint=index, event_type=candidate.event_type):
                result = book.apply_event(candidate)
                self.assertEqual(result.status, EventStatus.APPLIED)
                self.assertEqual(book.get_snapshot(), expected)
                self.assertEqual(book.check_invariants(), [])


if __name__ == "__main__":
    unittest.main()
