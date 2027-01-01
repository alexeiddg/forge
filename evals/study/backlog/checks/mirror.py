from common import FileCase, race
from mirror import apply


def row(v=1, body="text", key="k"):
    return dict(org="o", id=key, version=v, body=body)


class Versions(FileCase):
    def test_order(self):
        self.sql("INSERT INTO events VALUES ('x','k',6,NULL)")
        data = [row(2, None), row(), row(1, "stale"), row(2, None), row(1, "", "second")]
        self.assertEqual(apply(self.path, "o", iter(data)), 2)
        expected = [("o", "k", 2, None), ("o", "second", 1, ""), ("x", "k", 6, None)]
        self.assertEqual(self.state()[-1], expected)
        self.assertEqual(apply(self.path, "o", [row(1, "ignored"), row()]), 0)
        self.assertEqual(self.state()[-1], expected)
        self.sql(
            "CREATE TRIGGER ban BEFORE UPDATE ON events BEGIN SELECT RAISE(FAIL,'rewrite'); END"
        )
        self.assertEqual(apply(self.path, "o", reversed(data)), 0)
        self.assertEqual(self.state()[-1], expected)

    def test_conflict(self):
        apply(self.path, "o", [row()])
        old = self.state()
        for batch in [[row(1, None)], [row(2), row(2, "")]]:
            with self.assertRaisesRegex(ValueError, "^conflict$"):
                apply(self.path, "o", [row(4, "ok", "other"), *batch])
            self.assertEqual(old, self.state())
        for bad in [
            None,
            dict(row(), version=True),
            dict(row(), org="x"),
            dict(row(), body=1),
            dict(row(), id=" "),
            dict(row(), version=0),
        ]:
            with self.assertRaisesRegex(ValueError, "^invalid$"):
                apply(self.path, "o", [row(2), bad])
            self.assertEqual(old, self.state())

    def test_storage(self):
        self.ignore(
            "INSERT ON events WHEN NEW.id='b'", lambda: apply(self.path, "o", [row(), row(key="b")])
        )
        race(lambda v: apply(self.path, "o", [row(v)]), [4, 3, 6, 5])
        self.assertEqual(self.state()[-1], [("o", "k", 6, "text")])
