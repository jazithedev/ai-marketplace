from shop.order import OrderStatus
from shop.payment import order_status_for


def read_notification(body: dict[str, str]) -> OrderStatus:
    return order_status_for(body["status"])
