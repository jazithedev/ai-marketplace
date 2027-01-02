def refund_cents(paid_cents: int, requested_cents: int) -> int:
    if requested_cents > paid_cents:
        raise ValueError("A refund cannot be higher than the payment.")
    return requested_cents
