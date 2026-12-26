"""Apply the checkout rules and return a decision to the caller."""
from dataclasses import dataclass

from inventory import Inventory


@dataclass(frozen=True)
class Request:
    member_id: str
    book_id: str


@dataclass(frozen=True)
class Decision:
    status: str
    book_id: str


def checkout(request: Request, inventory: Inventory) -> Decision:
    copies = inventory.available(request.book_id)
    if copies is None:
        return Decision("unknown_book", request.book_id)
    if copies == 0:
        return Decision("unavailable", request.book_id)
    inventory.lend(request.book_id)
    return Decision("borrowed", request.book_id)
