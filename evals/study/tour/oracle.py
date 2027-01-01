"""Supplemental differential checks on tiny valid inputs, independent of the controls."""

import itertools
import random
import unittest


class Examples(unittest.TestCase):
    def test_paths(self):
        from paths import best

        rng = random.Random(408)
        for i in range(120):
            nodes = ["A", "Z", "b", "c", "δ"]
            start, end = rng.sample(nodes, 2)
            edges = [
                (rng.choice(nodes), rng.choice(nodes), rng.randrange(4), bool(rng.randrange(2)))
                for _ in range(16)
            ]
            accessible = bool(i % 2)
            # A cycle never improves the (time, edge count) objective.
            options = []
            rest = [n for n in nodes if n not in (start, end)]
            for length in range(len(rest) + 1):
                for middle in itertools.permutations(rest, length):
                    route = (start, *middle, end)
                    costs = [
                        min(
                            (
                                t
                                for a, b, t, ok in edges
                                if (a, b) == (u, v) and (ok or not accessible)
                            ),
                            default=None,
                        )
                        for u, v in itertools.pairwise(route)
                    ]
                    if None not in costs:
                        options.append((sum(costs), length, route))
            winner = min(options, default=None)
            expected = (winner[0], winner[2]) if winner else None
            self.assertEqual(best(iter(edges), start, end, accessible), expected, (i, edges))

    def test_labels(self):
        from labels import read

        rng = random.Random(167)
        for i in range(120):
            items = [
                "".join(rng.choice("é |\\\n🙂a") for _ in range(rng.randint(0, 8)))
                for _ in range(rng.randint(0, 8))
            ]
            text = "|".join(s.replace("\\", "\\\\").replace("|", "\\|") for s in items)
            if items and (i % 2 or not items[-1]):
                text += "|"
            stream = text.encode()
            cuts = [0, *sorted(rng.randrange(len(stream) + 1) for _ in range(9)), len(stream)]
            self.assertEqual(read(stream[a:b] for a, b in itertools.pairwise(cuts)), items, i)

    def test_visits(self):
        from visits import choose

        rng = random.Random(817)
        for i in range(120):
            options = [
                (k, rng.choice("axxy"), rng.randint(1, 6), rng.randint(0, 7))
                for k in rng.sample(list("axyBz0é"), 7)
            ]
            budget = rng.randint(0, 12)
            candidates = []
            for bits in itertools.product([False, True], repeat=len(options)):
                picked = list(itertools.compress(options, bits))
                if len({item[1] for item in picked}) != len(picked):
                    continue
                mins = sum(item[2] for item in picked)
                if mins <= budget:
                    candidates.append(
                        (
                            -sum(item[3] for item in picked),
                            mins,
                            tuple(sorted(item[0] for item in picked)),
                        )
                    )
            points, mins, ids = min(candidates)
            self.assertEqual(choose(iter(options), budget), (-points, mins, ids), (i, options))
