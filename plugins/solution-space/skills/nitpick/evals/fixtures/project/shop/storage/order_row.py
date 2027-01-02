from dataclasses import dataclass


@dataclass
class OrderRow:
    order_id: int | None = None
    status: str = ""
    total_cents: int = 0


def read_row(columns: dict[str, str]) -> OrderRow:
    row = OrderRow()
    row.order_id = int(columns["id"])
    row.status = columns["status"]
    row.total_cents = int(columns["total_cents"])
    return row
