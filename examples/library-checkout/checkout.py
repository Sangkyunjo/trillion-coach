"""Apply the checkout rules and return a decision to the caller."""
from __future__ import annotations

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
    position: int | None = None


def checkout(request: Request, inventory: Inventory) -> Decision:
    copies = inventory.available(request.book_id)
    if copies is None:
        return Decision("unknown_book", request.book_id)
    if copies == 0:
        position = inventory.reserve(request.book_id, request.member_id)
        return Decision("waitlisted", request.book_id, position)
    inventory.lend(request.book_id)
    return Decision("borrowed", request.book_id)
