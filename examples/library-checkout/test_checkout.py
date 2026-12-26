from dataclasses import dataclass
import unittest

from checkout import Decision, Request, checkout
from demo import EXAMPLE_COPIES, run_request
from inventory import Inventory


@dataclass(frozen=True)
class Case:
    label: str
    request: Request
    decision: Decision
    message: str


CASES = {
    "test_last_copy_is_lent": Case(
        "대출", Request("M-01", "B-01"), Decision("borrowed", "B-01"), "B-01 대출 완료",
    ),
    "test_unavailable_book_is_reserved": Case(
        "대기", Request("M-01", "B-02"), Decision("waitlisted", "B-02", 1), "B-02 대기 1번",
    ),
    "test_unknown_book_leaves_inventory_unchanged": Case(
        "미등록 도서", Request("M-01", "B-99"), Decision("unknown_book", "B-99"), "B-99 등록된 책 없음",
    ),
}


class CheckoutTest(unittest.TestCase):
    def setUp(self):
        self.inventory = Inventory(EXAMPLE_COPIES)

    def check_case(self, method):
        case = CASES[method]
        result, message = run_request(case.request, self.inventory)
        self.assertEqual(result, case.decision)
        self.assertEqual(message, case.message)

    def test_last_copy_is_lent(self):
        self.check_case("test_last_copy_is_lent")
        self.assertEqual(self.inventory.available("B-01"), 0)
        self.assertEqual(self.inventory.waitlists, {})

    def test_unavailable_book_is_reserved(self):
        self.check_case("test_unavailable_book_is_reserved")
        self.assertEqual(self.inventory.available("B-02"), 0)
        self.assertEqual(self.inventory.waitlists["B-02"], ["M-01"])

    def test_repeated_hold_keeps_place_without_duplication(self):
        first = checkout(Request("M-01", "B-02"), self.inventory)
        second = checkout(Request("M-02", "B-02"), self.inventory)
        again = checkout(Request("M-01", "B-02"), self.inventory)
        self.assertEqual((first.position, second.position, again.position), (1, 2, 1))
        self.assertEqual(self.inventory.waitlists["B-02"], ["M-01", "M-02"])

    def test_unknown_book_leaves_inventory_unchanged(self):
        self.check_case("test_unknown_book_leaves_inventory_unchanged")
        self.assertEqual(self.inventory.copies, EXAMPLE_COPIES)
        self.assertEqual(self.inventory.waitlists, {})


if __name__ == "__main__":
    unittest.main()
