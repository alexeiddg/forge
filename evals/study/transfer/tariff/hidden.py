import random
import unittest
from datetime import UTC, datetime, timedelta
from zoneinfo import ZoneInfo

from domain import minutes
from service import quote

A = datetime(2020, 1, 1, tzinfo=UTC)
B = A + timedelta(seconds=1)


def entry(a=A, b=B, k="x"):
    return dict(account=k, start=a, end=b)


class Contract(unittest.TestCase):
    def test_validation(self):
        for a, b in ((A, A), (B, A), (A.replace(tzinfo=None), B), (None, B), (A, "")):
            with self.assertRaises(ValueError):
                minutes(a, b)
            with self.assertRaises(ValueError):
                quote([entry(), entry(a, b)], 3)
        for bad in (None, {}, entry(k=""), entry(k=1)):
            with self.assertRaises(ValueError):
                quote([bad], 3)
        for cents in (0, -1, True, 1.0):
            with self.assertRaises(ValueError):
                quote([], cents)

    def test_precision(self):
        m = 600_000_000
        end = A + timedelta(minutes=m, microseconds=1)
        self.assertEqual(minutes(A, end), m + 1)
        self.assertEqual(quote([entry(A, end)], 3), [("x", (m + 1) * 3)])

    def test_fold(self):
        a = datetime(2024, 11, 3, 1, 40, tzinfo=ZoneInfo("America/New_York"), fold=0)
        b = a.replace(minute=10, fold=1)
        self.assertEqual(minutes(a, b), 30)
        self.assertEqual(quote([entry(a, b), entry(a.astimezone(UTC), b)], 3), [("x", 90)])

    def test_union(self):
        for seed in range(24):
            rng = random.Random(seed)
            used = {}
            rows = []
            for _ in range(32):
                i = rng.randrange(310)
                j = i + rng.randrange(1, 43)
                k = rng.choice("cab")
                used.setdefault(k, set()).update(range(i, j))
                rows.append(entry(A + timedelta(seconds=i), A + timedelta(seconds=j), k))
            self.assertEqual(
                quote(iter(rows), 7),
                [(k, 7 * ((len(used[k]) + 59) // 60)) for k in sorted(used)],
            )
