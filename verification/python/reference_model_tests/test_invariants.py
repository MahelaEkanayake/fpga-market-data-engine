from __future__ import annotations

import unittest

from software.reference_engine import OrderBook, Side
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


if __name__ == "__main__":
    unittest.main()
