from common import FileCase, race
from lease import claim, finish


class Worker(FileCase):
    def setUp(self):
        super().setUp()
        self.sql("INSERT INTO pending VALUES('o','k',0,null,0,'ready'),('x','k',1,'w',100,'held')")

    def row(self):
        return self.sql("SELECT generation, holder,until_ms,state FROM pending WHERE org='o'")[0]

    def test_fence(self):
        p = (self.path, "o", "k", "w")
        self.assertEqual(claim(*p, 10, 5), 1)
        self.assertEqual(claim(*p, 14, 8), 1)
        self.assertEqual(self.row(), (1, "w", 15, "held"))
        self.assertFalse(finish(*p, 1, 15, "sent"))
        self.assertEqual(claim(*p, 15, 10), 2)
        self.assertIs(finish(*p, 1, 16, "sent"), False)
        self.assertIs(finish(self.path, "o", "k", "v", 2, 16, "retry"), False)
        self.assertEqual(self.row(), (2, "w", 25, "held"))
        self.assertIs(finish(*p, 2, 16, "denied"), True)
        self.assertEqual(self.row(), (2, None, 0, "denied"))
        self.assertIsNone(claim(*p, 26, 4))
        self.assertEqual(self.sql("SELECT state FROM pending WHERE org='x'"), [("held",)])

    def test_dead(self):
        p = (self.path, "o", "k", "w")
        for n in range(1, 4):
            self.assertEqual(claim(*p, n * 10, 8), n)
            self.assertIs(finish(*p, n, n * 10 + 1, "retry"), True)
            self.assertEqual(self.row(), (n, None, 0, "ready" if n < 3 else "dead"))
        self.assertIsNone(claim(*p, 50, 8))
        self.sql("UPDATE pending SET state='held',holder='w',until_ms=51 WHERE org='o'")
        self.assertEqual(claim(*p, 50, 8), 3)
        self.assertIsNone(claim(*p, 51, 8))
        self.assertEqual(self.row(), (3, None, 0, "dead"))

    def test_race(self):
        p = (self.path, "o", "k")
        self.ignore("UPDATE ON pending", lambda: claim(*p, "w", 1, 10))
        tokens = race(lambda w: claim(*p, w, 1, 10), ["a", "b", "c"])
        self.assertCountEqual(tokens, [1, None, None])
        winner = self.row()[1]
        self.ignore("UPDATE ON pending", lambda: finish(*p, winner, 1, 2, "sent"))
        self.assertIs(finish(*p, winner, 1, 2, "sent"), True)
        self.assertIs(finish(*p, winner, 1, 2, "sent"), False)
        self.assertIsNone(claim(*p, winner, 2, 10))
