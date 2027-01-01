"""Additional model comparisons for the depot. Keep these outside the task directory."""

import random
import sqlite3
import tempfile
import unittest
from collections import Counter
from contextlib import closing
from pathlib import Path

import feed
import materials
import reserve
import windows


class Compare(unittest.TestCase):
    def test_windows(self):
        rng = random.Random(832)
        for _ in range(120):
            caps = {"A": rng.randrange(4), "B": rng.randrange(4)}
            loads = [
                (rng.choice(list(caps)), x, x + rng.randint(1, 6), rng.randint(1, 5))
                for x in rng.choices(range(-5, 5), k=rng.randrange(15))
            ]
            expected = []
            for k, c in caps.items():
                values = []
                for t in range(-5, 12):
                    excess = (
                        sum(n for resource, a, b, n in loads if resource == k and a <= t < b) - c
                    )
                    if excess > 0:
                        values.append(excess)
                    elif values:
                        expected.append((k, t - len(values), t, max(values), sum(values)))
                        values = []
            self.assertEqual(windows.over(iter(loads), caps), expected)

    def test_materials(self):
        rng = random.Random(221)
        for _ in range(120):
            # All edges point to larger indices. Expand independently in that order.
            names = list("ABCDEFGHI")
            recipes = {}
            for i, name in enumerate(names[:-2]):
                children = rng.sample(names[i + 1 :], rng.randint(1, min(3, len(names) - i - 1)))
                recipes[name] = (rng.randint(1, 6), {c: rng.randint(1, 3) for c in children})
            orders = [(rng.choice(names), rng.randint(1, 5)) for _ in range(rng.randrange(15))]
            want = Counter()
            for item, n in orders:
                want[item] += n
            for key, (size, parts) in recipes.items():
                count = want.pop(key, 0)
                batches, extra = divmod(count, size)
                if count:
                    for k, n in parts.items():
                        want[k] += n * (batches + bool(extra))
            shuffled = list(recipes.items())
            rng.shuffle(shuffled)
            self.assertEqual(materials.need(iter(orders), dict(shuffled)), dict(want))

    def test_feed(self):
        rng = random.Random(120)
        for _ in range(120):
            cursor = rng.randrange(6)
            rows = [
                ("A", i, rng.choice("pq"), rng.choice([0, 1, 2, None]))
                for i in range(1, 15)
                if rng.random() < 0.85
            ]
            rows += rows[:3]
            rng.shuffle(rows)
            stop = cursor
            want = {}
            for _, i, k, v in sorted(set(rows)):
                if i == stop + 1:
                    stop = i
                    want[k] = v
            self.assertEqual(feed.advance("A", cursor, iter(rows)), (stop, want))

    def test_reserve(self):
        rng = random.Random(601)
        with tempfile.TemporaryDirectory() as d, closing(sqlite3.connect(Path(d) / "db")) as db:
            current = {(t, k): 25 for t in "AB" for k in "pq"}
            expected = {}
            db.executescript("""
                CREATE TABLE stock(t TEXT, part TEXT, qty INTEGER NOT NULL, PRIMARY KEY(t,part));
                CREATE TABLE claims(t TEXT, req TEXT, part TEXT, qty INTEGER NOT NULL, PRIMARY KEY(t,req,part));
            """)
            db.executemany(
                "INSERT INTO stock VALUES(?,?,?)", [(t, k, v) for (t, k), v in current.items()]
            )
            db.commit()
            for i in range(120):
                tenant = rng.choice("AB")
                req = str(rng.randrange(1 + i // 3))
                items = [(rng.choice("pq"), rng.randint(1, 3)) for _ in range(rng.randint(1, 3))]
                key = (tenant, req)
                if key in expected and i % 2 == 0:
                    items = list(expected[key].items())
                payload = Counter()
                for part, n in items:
                    payload[part] += n
                args = (Path(d) / "db", tenant, req, iter(items))
                if key in expected:
                    if payload == expected[key]:
                        self.assertIs(reserve.take(*args), False)
                    else:
                        with self.assertRaisesRegex(ValueError, "^conflict$"):
                            reserve.take(*args)
                elif any(current[tenant, k] < n for k, n in payload.items()):
                    with self.assertRaisesRegex(ValueError, "^short$"):
                        reserve.take(*args)
                else:
                    self.assertIs(reserve.take(*args), True)
                    expected[key] = payload
                    for part, n in payload.items():
                        current[tenant, part] -= n
                self.assertEqual(
                    sorted(db.execute("SELECT * FROM stock")),
                    sorted((t, k, n) for (t, k), n in current.items()),
                )
                self.assertEqual(
                    sorted(db.execute("SELECT * FROM claims")),
                    sorted((t, r, k, n) for (t, r), p in expected.items() for k, n in p.items()),
                )
