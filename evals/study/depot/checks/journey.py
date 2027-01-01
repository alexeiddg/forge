import depot
from common import Fixture


class Journey(Fixture):
    def test_reserve(self):
        recipes = {"kit": (2, {"p": 2})}
        args = ([("kit", 1), ("kit", 2)], recipes)
        self.assertEqual(
            depot.preview("a", 1, [("a", 2, "p", 1)], *args, [("a", 0, 1, 4)], {"a": 2}),
            ((2, {"p": 1}), {"p": 4}, [("a", 0, 1, 2, 2)]),
        )
        self.assertIs(depot.claim(self.path, "a", "r", *args), True)
        self.assertIs(depot.claim(self.path, "a", "r", *args), False)
        self.assertEqual(self.state()[0][0], ("a", "p", 1))
