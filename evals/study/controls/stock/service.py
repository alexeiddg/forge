import sqlite3
from contextlib import closing

from domain import setup as setup


def _balance(db, name):
    row = db.execute("SELECT balance FROM depots WHERE name=?", (name,)).fetchone()
    if row is None or type(row[0]) is not int or not 0 <= row[0] <= 100:
        raise RuntimeError(f"Missing or invalid balance for depot {name!r}")
    return row[0]


def _write_one(db, statement, parameters):
    if db.execute(statement, parameters).rowcount != 1:
        raise RuntimeError("Transfer write did not affect exactly one row")


def move(path, key, source, destination, qty):
    if not all(isinstance(value, str) and value for value in (key, source, destination)):
        raise ValueError("Transfer and depot IDs must be nonempty strings")
    if source == destination:
        raise ValueError("Transfer requires different depots")
    if type(qty) is not int or not 1 <= qty <= 100:
        raise ValueError("Quantity must be an integer from 1 to 100")

    with closing(sqlite3.connect(path)) as db, db:
        db.execute("BEGIN IMMEDIATE")
        receipt = db.execute("SELECT src, dst, qty FROM moves WHERE id=?", (key,)).fetchone()
        if receipt is not None:
            if receipt != (source, destination, qty):
                raise ValueError("Transfer ID already belongs to another payload")
            return True

        available = _balance(db, source)
        occupied = _balance(db, destination)
        if available < qty or occupied + qty > 100:
            return False

        update = "UPDATE depots SET balance=? WHERE name=?"
        _write_one(db, update, (available - qty, source))
        _write_one(db, update, (occupied + qty, destination))
        _write_one(db, "INSERT INTO moves VALUES(?,?,?,?)", (key, source, destination, qty))
        return True
