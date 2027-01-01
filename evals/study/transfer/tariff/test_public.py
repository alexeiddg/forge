import unittest
from datetime import UTC, datetime, timedelta

from domain import minutes
from service import quote


class Test(unittest.TestCase):
    def test_one(self):
        a = datetime(2024, 1, 1, tzinfo=UTC)
        b = a + timedelta(minutes=3)
        self.assertEqual(minutes(a, b), 3)
        self.assertEqual(quote([dict(account="x", start=a, end=b)], 4), [("x", 12)])
