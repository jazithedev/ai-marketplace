import unittest

from shop.delivery import delivery_cents


class DeliveryTest(unittest.TestCase):
    def test_delivery_is_free_from_forty_euro(self):
        self.assertEqual(0, delivery_cents(4000))
