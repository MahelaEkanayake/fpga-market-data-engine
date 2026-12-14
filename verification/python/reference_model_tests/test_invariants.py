from __future__ import annotations

import copy
import unittest

from software.reference_engine import OrderBook, Side
from software.reference_engine.model import Order, _PriceLevel
from .common import add, cancel, delete, execute, replace


class TestInvariants(unittest.TestCase):
    def test_invariants_hold_after_mixed_operations(self):
        book = OrderBook()
        operations = [
            add(1, Side.BUY, 2500, 500),
            add(2, Side.BUY, 2500, 300),
            add(3, Side.SELL, 2600, 700),
            cancel(1, 100),
            execute(2, 100),
            replace(3, 4, 2610, 600),
            delete(1),
        ]
        for operation in operations:
            self.assertTrue(book.apply_event(operation).accepted)
            self.assertEqual(book.check_invariants(), [])

    def test_checker_detects_orphan_order(self):
        book = OrderBook()
        book.apply_event(add(1, Side.BUY, 2500, 10))
        book._price_levels.clear()  # Deliberate corruption for checker test.
        violations = book.check_invariants()
        self.assertTrue(any(item.startswith("INV-016") for item in violations))

    def test_checker_detects_unknown_fifo_reference(self):
        book = OrderBook()
        book.apply_event(add(1, Side.BUY, 2500, 10))
        book._price_levels[(Side.BUY, 2500)].order_ids.append(99)
        violations = book.check_invariants()
        self.assertTrue(any(item.startswith("INV-013") for item in violations))

    def test_checker_detects_duplicate_fifo_reference(self):
        book = OrderBook()
        book.apply_event(add(1, Side.BUY, 2500, 10))
        book._price_levels[(Side.BUY, 2500)].order_ids.append(1)
        violations = book.check_invariants()
        self.assertTrue(any(item.startswith("INV-012") for item in violations))

    def test_checker_detects_wrong_price_level_membership(self):
        book = OrderBook()
        book.apply_event(add(1, Side.BUY, 2500, 10))
        level = book._price_levels.pop((Side.BUY, 2500))
        book._price_levels[(Side.BUY, 2510)] = level
        violations = book.check_invariants()
        self.assertTrue(any(item.startswith("INV-014") for item in violations))

    def test_checker_detects_empty_price_level(self):
        book = OrderBook()
        book.apply_event(add(1, Side.BUY, 2500, 10))
        book._price_levels[(Side.BUY, 2500)].order_ids.clear()
        violations = book.check_invariants()
        self.assertTrue(any(item.startswith("INV-011") for item in violations))

    def test_checker_detects_order_and_level_capacity_corruption(self):
        from software.reference_engine.model import Order, _PriceLevel

        book = OrderBook(max_orders=1, max_price_levels=1)
        book.apply_event(add(1, Side.BUY, 2500, 10))
        book._orders[2] = Order(2, Side.SELL, 2600, 20)
        book._price_levels[(Side.SELL, 2600)] = _PriceLevel([2])
        violations = book.check_invariants()
        self.assertTrue(any(item.startswith("INV-001") for item in violations))
        self.assertTrue(any(item.startswith("INV-002") for item in violations))

    def test_checker_detects_invalid_order_quantity_price_and_side(self):
        from software.reference_engine.model import Order

        book = OrderBook()
        book.apply_event(add(1, Side.BUY, 2500, 10))

        book._orders[1] = Order(1, Side.BUY, 2500, 0)
        violations = book.check_invariants()
        self.assertTrue(any(item.startswith("INV-005") for item in violations))

        book._orders[1] = Order(1, Side.BUY, 0, 10)
        violations = book.check_invariants()
        self.assertTrue(any(item.startswith("INV-006") for item in violations))

        book._orders[1] = Order(1, 99, 2500, 10)
        violations = book.check_invariants()
        self.assertTrue(any(item.startswith("INV-007") for item in violations))


    def test_checker_detects_order_dictionary_key_mismatch(self):
        book = OrderBook()
        book.apply_event(add(1, Side.BUY, 2500, 10))
        book._orders[1] = Order(2, Side.BUY, 2500, 10)
        violations = book.check_invariants()
        self.assertTrue(any(item.startswith("INV-003") for item in violations))

    def test_checker_detects_nonpositive_or_invalid_active_order_key(self):
        book = OrderBook()
        book._orders[-1] = Order(-1, Side.BUY, 2500, 10)
        book._price_levels[(Side.BUY, 2500)] = _PriceLevel([-1])
        violations = book.check_invariants()
        self.assertTrue(any(item.startswith("INV-004") for item in violations))
        self.assertTrue(any(item.startswith("INV-020") for item in violations))

    def test_checker_detects_malformed_price_level_key(self):
        book = OrderBook()
        book.apply_event(add(1, Side.BUY, 2500, 10))
        level = book._price_levels.pop((Side.BUY, 2500))
        book._price_levels["not-a-two-part-key"] = level
        violations = book.check_invariants()
        self.assertTrue(any(item.startswith("INV-008") for item in violations))

    def test_checker_rejects_boolean_side_and_invalid_price_level_ranges(self):
        cases = (
            ((False, 2500), "INV-009"),
            ((Side.BUY, True), "INV-010"),
            ((Side.BUY, 0), "INV-010"),
            ((Side.SELL, 1 << 32), "INV-010"),
        )
        for key, expected_code in cases:
            with self.subTest(key=key):
                book = OrderBook()
                book.apply_event(add(1, Side.BUY, 2500, 10))
                level = book._price_levels.pop((Side.BUY, 2500))
                book._price_levels[key] = level
                violations = book.check_invariants()
                self.assertTrue(any(item.startswith(expected_code) for item in violations), violations)

    def test_checker_detects_cross_queue_duplicate_membership(self):
        book = OrderBook()
        book.apply_event(add(1, Side.BUY, 2500, 10))
        book._price_levels[(Side.SELL, 2600)] = _PriceLevel([1])
        violations = book.check_invariants()
        self.assertTrue(any(item.startswith("INV-015") for item in violations))

    def test_checker_detects_corrupt_best_bid_and_best_ask_calculations(self):
        book = OrderBook()
        book.apply_event(add(1, Side.BUY, 2500, 10))
        book.apply_event(add(2, Side.SELL, 2600, 10))
        book.get_best_bid = lambda: 2400
        book.get_best_ask = lambda: 2700
        violations = book.check_invariants()
        self.assertTrue(any(item.startswith("INV-017") for item in violations))
        self.assertTrue(any(item.startswith("INV-018") for item in violations))

    def test_checker_detects_malformed_order_record_and_fifo_queue(self):
        book = OrderBook()
        book.apply_event(add(1, Side.BUY, 2500, 10))
        book._orders[1] = object()
        violations = book.check_invariants()
        self.assertTrue(any(item.startswith("INV-019") for item in violations))

        book = OrderBook()
        book.apply_event(add(1, Side.BUY, 2500, 10))
        book._price_levels[(Side.BUY, 2500)].order_ids = (1,)
        violations = book.check_invariants()
        self.assertTrue(any(item.startswith("INV-020") for item in violations))

    def test_checker_rejects_boolean_order_fields(self):
        book = OrderBook()
        book.apply_event(add(1, Side.BUY, 2500, 10))
        book._orders[1] = Order(1, False, True, True)
        violations = book.check_invariants()
        self.assertTrue(any(item.startswith("INV-005") for item in violations))
        self.assertTrue(any(item.startswith("INV-006") for item in violations))
        self.assertTrue(any(item.startswith("INV-007") for item in violations))

    def test_checker_does_not_mutate_corrupted_state(self):
        book = OrderBook()
        book.apply_event(add(1, Side.BUY, 2500, 10))
        book._price_levels[(Side.BUY, 2500)].order_ids.append(99)
        before_orders = copy.deepcopy(book._orders)
        before_levels = copy.deepcopy(book._price_levels)
        before_valid = book.book_valid
        first = book.check_invariants()
        second = book.check_invariants()
        self.assertTrue(first)
        self.assertEqual(first, second)
        self.assertEqual(book._orders, before_orders)
        self.assertEqual(book._price_levels, before_levels)
        self.assertEqual(book.book_valid, before_valid)


if __name__ == "__main__":
    unittest.main()
