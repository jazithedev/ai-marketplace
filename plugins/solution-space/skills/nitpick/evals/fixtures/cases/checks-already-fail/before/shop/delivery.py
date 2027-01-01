FREE_DELIVERY_FROM_CENTS = 5000


def delivery_cents(total_cents: int) -> int:
    return 0 if total_cents >= FREE_DELIVERY_FROM_CENTS else 499
