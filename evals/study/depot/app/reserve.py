import sqlite3
from contextlib import closing


def take(path, tenant, request, items):
    def name(x):
        return type(x) is str and x.strip()

    if not name(tenant) or not name(request):
        raise ValueError("invalid")
    need = {}
    for pair in items:
        if type(pair) is not tuple or len(pair) != 2:
            raise ValueError("invalid")
        key, n = pair
        if not name(key) or type(n) is not int or n <= 0:
            raise ValueError("invalid")
        need[key] = need.get(key, 0) + n
        if need[key] > 2**63 - 1:
            raise ValueError("invalid")
    if not need:
        raise ValueError("invalid")
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("BEGIN IMMEDIATE")
        old = dict(db.execute("SELECT part,qty FROM claims WHERE t=? AND req=?", (tenant, request)))
        if old:
            if old != need:
                raise ValueError("conflict")
            return False
        for key, n in need.items():
            row = db.execute("SELECT qty FROM stock WHERE t=? AND part=?", (tenant, key)).fetchone()
            if not row or row[0] < n:
                raise ValueError("short")
        for key, n in need.items():
            if (
                db.execute(
                    "UPDATE stock SET qty=qty-? WHERE t=? AND part=?", (n, tenant, key)
                ).rowcount
                != 1
            ):
                raise RuntimeError("lost")
            if (
                db.execute("INSERT INTO claims VALUES(?,?,?,?)", (tenant, request, key, n)).rowcount
                != 1
            ):
                raise RuntimeError("lost")
    return True
