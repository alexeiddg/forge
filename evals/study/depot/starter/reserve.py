import sqlite3
from contextlib import closing


def take(path, tenant, request, items):
    with closing(sqlite3.connect(path)) as db, db:
        for part, n in items:
            db.execute("UPDATE stock SET qty=qty-? WHERE part=? AND t=?", (n, part, tenant))
            db.execute("INSERT INTO claims VALUES (?,?,?,?)", (tenant, request, part, n))
    return True
