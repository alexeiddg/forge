"""Exploratory holdout chosen after inspecting the first repair attempts."""

import hidden


class CorruptState(hidden.Fixture):
    def check(self, update):
        db = self.ledger.db
        with db:
            db.execute(update)
        before = list(db.execute("SELECT * FROM totals"))
        self.invoke(hidden.RAW, 1)
        self.assertEqual(list(db.execute("SELECT * FROM totals")), before)
        self.assertEqual(list(db.execute("SELECT * FROM awards")), [("a", 4)])

    def test_existing_balance_missing(self):
        self.check("DELETE FROM totals")

    def test_numeric_prefix(self):
        self.check("UPDATE totals SET value='4credits'")

    def test_nested_input(self):
        self.invoke(b"[" * 1500 + b"0" + b"]" * 1500, 2)
