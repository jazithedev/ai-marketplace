import unittest

from shop.errors import EmptyOrderError
from shop.order import OrderLine, total_cents
from shop.storage.order_row import read_row


class OrderTest(unittest.TestCase):
    def test_total_adds_every_line(self):
        lines = [OrderLine("mug", 1250, 2), OrderLine("pen", 199, 1)]
        self.assertEqual(2699, total_cents(lines))

    def test_an_empty_order_has_no_total(self):
        with self.assertRaises(EmptyOrderError):
            total_cents([])

    def test_a_row_is_read_from_its_columns(self):
        row = read_row({"id": "7", "status": "paid", "total_cents": "2699"})
        self.assertEqual((7, "paid", 2699), (row.order_id, row.status, row.total_cents))
