import unittest

from checkout import Decision, Request, checkout
from demo import show
from inventory import Inventory


class CheckoutTest(unittest.TestCase):
    def setUp(self):
        self.inventory = Inventory({"B-01": 1, "B-02": 0})

    def test_last_copy_is_lent(self):
        result = checkout(Request("M-01", "B-01"), self.inventory)
        self.assertEqual(result, Decision("borrowed", "B-01"))
        self.assertEqual(self.inventory.available("B-01"), 0)
        self.assertEqual(self.inventory.waitlists, {})
        self.assertEqual(show(result), "B-01 대출 완료")

    def test_unavailable_book_is_reserved(self):
        result = checkout(Request("M-01", "B-02"), self.inventory)
        self.assertEqual(result, Decision("waitlisted", "B-02", 1))
        self.assertEqual(self.inventory.available("B-02"), 0)
        self.assertEqual(self.inventory.waitlists["B-02"], ["M-01"])
        self.assertEqual(show(result), "B-02 대기 1번")

    def test_repeated_hold_keeps_place_without_duplication(self):
        first = checkout(Request("M-01", "B-02"), self.inventory)
        second = checkout(Request("M-02", "B-02"), self.inventory)
        again = checkout(Request("M-01", "B-02"), self.inventory)
        self.assertEqual((first.position, second.position, again.position), (1, 2, 1))
        self.assertEqual(self.inventory.waitlists["B-02"], ["M-01", "M-02"])

    def test_unknown_book_leaves_inventory_unchanged(self):
        result = checkout(Request("M-01", "B-99"), self.inventory)
        self.assertEqual(result, Decision("unknown_book", "B-99"))
        self.assertEqual(self.inventory.copies, {"B-01": 1, "B-02": 0})
        self.assertEqual(self.inventory.waitlists, {})
        self.assertEqual(show(result), "B-99 등록된 책 없음")


if __name__ == "__main__":
    unittest.main()
