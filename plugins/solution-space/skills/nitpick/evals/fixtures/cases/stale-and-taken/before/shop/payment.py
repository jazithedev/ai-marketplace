from shop.errors import UnknownStatusError
from shop.order import OrderStatus

PAYMENT_STARTED = "STARTED"
PAYMENT_DONE = "DONE"
PAYMENT_REFUSED = "REFUSED"


def order_status_for(payment_status: str) -> OrderStatus:
    if payment_status == PAYMENT_STARTED:
        return OrderStatus.PENDING
    if payment_status == PAYMENT_DONE:
        return OrderStatus.PAID
    if payment_status == PAYMENT_REFUSED:
        return OrderStatus.CANCELLED
    raise UnknownStatusError(f"Unknown payment status: {payment_status}")
