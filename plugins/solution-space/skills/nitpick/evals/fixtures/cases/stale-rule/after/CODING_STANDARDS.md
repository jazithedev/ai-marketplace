# Coding standards

Python code in `shop/`. No tool checks these rules.

- **Categories**: use an `Enum` for statuses, types and other fixed sets of values. Do not use string constants for them.
- **Errors**: raise a class from `shop/errors.py`, not a built-in exception.
- **Money**: use whole cents in an `int`. Do not use `float`.
