"""An in-memory inventory for the library checkout demo."""
from __future__ import annotations


class Inventory:
    def __init__(self, copies: dict[str, int]) -> None:
        self.copies = dict(copies)

    def available(self, book_id: str) -> int | None:
        return self.copies.get(book_id)

    def lend(self, book_id: str) -> None:
        self.copies[book_id] -= 1
