"""Take a request from the terminal and display its result."""
import argparse

from checkout import Decision, Request, checkout
from inventory import Inventory


EXAMPLE_COPIES = {"B-01": 1, "B-02": 0}


def show(decision: Decision) -> str:
    if decision.status == "borrowed":
        return f"{decision.book_id} 대출 완료"
    if decision.status == "waitlisted":
        return f"{decision.book_id} 대기 {decision.position}번"
    return f"{decision.book_id} 등록된 책 없음"


def run_request(request: Request, inventory: Inventory) -> tuple[Decision, str]:
    result = checkout(request, inventory)
    return result, show(result)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("member_id")
    parser.add_argument("book_id")
    args = parser.parse_args()
    request = Request(args.member_id, args.book_id)
    _, message = run_request(request, Inventory(EXAMPLE_COPIES))
    print(message)


if __name__ == "__main__":
    main()
