from dataclasses import dataclass
from enum import Enum

from shop.errors import EmptyOrderError


class OrderStatus(Enum):
    PENDING = "pending"
    PAID = "paid"
    CANCELLED = "cancelled"


@dataclass(frozen=True)
class OrderLine:
    name: str
    price_cents: int
    quantity: int


def total_cents(lines: list[OrderLine]) -> int:
    if not lines:
        raise EmptyOrderError("An order needs at least one line.")
    return sum(line.price_cents * line.quantity for line in lines)
