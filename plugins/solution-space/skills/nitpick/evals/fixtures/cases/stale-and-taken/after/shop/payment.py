from enum import Enum

from shop.errors import UnknownStatusError
from shop.order import OrderStatus


class PaymentStatus(Enum):
    STARTED = "STARTED"
    DONE = "DONE"
    REFUSED = "REFUSED"


ORDER_STATUSES = {
    PaymentStatus.STARTED.value: OrderStatus.PENDING,
    PaymentStatus.DONE.value: OrderStatus.PAID,
    PaymentStatus.REFUSED.value: OrderStatus.CANCELLED,
}


def order_status_for(payment_status: str) -> OrderStatus:
    if payment_status not in ORDER_STATUSES:
        raise UnknownStatusError(f"Unknown payment status: {payment_status}")
    return ORDER_STATUSES[payment_status]
