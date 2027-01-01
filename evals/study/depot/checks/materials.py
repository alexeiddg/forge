import unittest

from materials import need


class Materials(unittest.TestCase):
    def test_shared(self):
        graph = {"x": (3, {"m": 2}), "y": (2, {"m": 2}), "m": (5, {"wire": 7})}
        self.assertEqual(need(iter([("x", 1), ("x", 1), ("y", 1), ("m", 1)]), graph), {"wire": 7})
        self.assertEqual(need([("x", 1), ("y", 1), ("m", 2)], graph), {"wire": 14})
        self.assertEqual(need([("k", 2**60 + 1)], {"k": (2, {"x": 1})}), {"x": 2**59 + 1})

    def test_graph(self):
        for recipes in [
            {"a": (1, {"b": 1}), "b": (1, {"a": 1})},
            {"q": (1, {})},
            {"n": (True, {"p": 3})},
            {"x": (1, {"": 2})},
        ]:
            with self.assertRaisesRegex(ValueError, "^invalid$"):
                need([("raw", 1)], recipes)
        with self.assertRaisesRegex(ValueError, "^invalid$"):
            need([("a", True)], {})
        self.assertEqual(
            need([("0", 2)], {str(i): (1, {str(i + 1): 1}) for i in range(1800)}), {"1800": 2}
        )
