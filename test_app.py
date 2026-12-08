import unittest
from pathlib import Path

from app import parse_rules, quote, rank


class RefundTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rules = parse_rules(Path(__file__).with_name("tariffs.txt"))

    def test_indigo_cutoff(self):
        self.assertEqual(quote(self.rules, "6E", "DOMESTIC", "CANCEL", 8000, 24)["refund"], 5500)

    def test_indigo_late(self):
        self.assertEqual(quote(self.rules, "6E", "DOMESTIC", "CANCEL", 8000, 23)["refund"], 5000)

    def test_air_india_waiver(self):
        self.assertEqual(quote(self.rules, "AI", "DOMESTIC", "CANCEL", 8000, 1, True)["refund"], 7750)

    def test_emirates_waiver_ineligible(self):
        self.assertEqual(quote(self.rules, "EK", "GULF", "CANCEL", 8000, 1, True)["refund"], 3100)

    def test_air_india_refund_floor(self):
        self.assertEqual(quote(self.rules, "AI", "DOMESTIC", "CANCEL", 100, 24)["refund"], 0)

    def test_unknown_market(self):
        with self.assertRaises(ValueError):
            quote(self.rules, "EK", "DOMESTIC", "CANCEL", 8000, 48)

    def test_retrieval_and_change(self):
        self.assertEqual(rank(self.rules, "emirates gulf date change")[0].action, "CHANGE")
        change = quote(self.rules, "EK", "GULF", "CHANGE", 8000, 48)
        self.assertEqual(change["change_fee_before_fare_difference"], 3450)
