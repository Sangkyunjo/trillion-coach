"""An in-memory inventory for the library checkout demo."""
from __future__ import annotations


class Inventory:
    def __init__(self, copies: dict[str, int]) -> None:
        self.copies = dict(copies)
        self.waitlists: dict[str, list[str]] = {}

    def available(self, book_id: str) -> int | None:
        return self.copies.get(book_id)

    def lend(self, book_id: str) -> None:
        self.copies[book_id] -= 1

    def reserve(self, book_id: str, member_id: str) -> int:
        queue = self.waitlists.setdefault(book_id, [])
        if member_id not in queue:
            queue.append(member_id)
        return queue.index(member_id) + 1
