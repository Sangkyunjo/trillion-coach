"""Take a request from the terminal and display its result."""
import argparse

from checkout import Decision, Request, checkout
from inventory import Inventory


def show(decision: Decision) -> str:
    if decision.status == "borrowed":
        return f"{decision.book_id} 대출 완료"
    if decision.status == "waitlisted":
        return f"{decision.book_id} 대기 {decision.position}번"
    return f"{decision.book_id} 등록된 책 없음"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("member_id")
    parser.add_argument("book_id")
    args = parser.parse_args()
    inventory = Inventory({"B-01": 1, "B-02": 0})
    request = Request(args.member_id, args.book_id)
    print(show(checkout(request, inventory)))


if __name__ == "__main__":
    main()
