import sqlite3
from contextlib import closing

from domain import setup as setup


def move(path, key, source, destination, qty):
    with closing(sqlite3.connect(path)) as db, db:
        if db.execute("SELECT 1 FROM moves WHERE id=?", (key,)).fetchone():
            return True
        db.execute("UPDATE depots SET balance=balance-? WHERE name=?", (qty, source))
        db.commit()
        db.execute("UPDATE depots SET balance=balance+? WHERE name=?", (qty, destination))
        db.execute("INSERT INTO moves VALUES(?,?,?,?)", (key, source, destination, qty))
        return True
