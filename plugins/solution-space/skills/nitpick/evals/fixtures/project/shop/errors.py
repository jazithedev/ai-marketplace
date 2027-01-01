class ShopError(Exception):
    pass


class UnknownStatusError(ShopError):
    pass


class EmptyOrderError(ShopError):
    pass
