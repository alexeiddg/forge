import sqlite3
from contextlib import closing


def setup(path):
    with closing(sqlite3.connect(path)) as db:
        db.executescript("""
            CREATE TABLE depots(name TEXT PRIMARY KEY, balance INTEGER);
            CREATE TABLE moves(id TEXT PRIMARY KEY, src TEXT, dst TEXT, qty INTEGER);
        """)
