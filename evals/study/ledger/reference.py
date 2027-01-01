import sqlite3
from contextlib import closing


def setup(path):
    with closing(sqlite3.connect(path)) as db:
        db.executescript("""
            CREATE TABLE events(event TEXT PRIMARY KEY, available INTEGER NOT NULL);
            CREATE TABLE bookings(
                tenant TEXT, token TEXT, event TEXT, qty INTEGER,
                cancelled INTEGER DEFAULT 0, PRIMARY KEY(tenant, token)
            );
        """)


def reserve(path, tenant, token, event, qty):
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("BEGIN IMMEDIATE")
        existing = db.execute(
            "SELECT event, qty FROM bookings WHERE tenant=? AND token=?", (tenant, token)
        ).fetchone()
        if existing:
            if existing != (event, qty):
                raise ValueError("key reused")
            return True
        changed = db.execute(
            """UPDATE events SET available=available-?
                                WHERE event=? AND available>=?""",
            (qty, event, qty),
        )
        if not changed.rowcount:
            return False
        db.execute(
            "INSERT INTO bookings(tenant, token, event, qty) VALUES(?,?,?,?)",
            (tenant, token, event, qty),
        )
        return True


def cancel(path, tenant, token):
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("BEGIN IMMEDIATE")
        row = db.execute(
            """UPDATE bookings SET cancelled=1
                            WHERE tenant=? AND token=? AND cancelled=0
                            RETURNING event, qty""",
            (tenant, token),
        ).fetchone()
        if not row:
            return False
        event, qty = row
        db.execute("UPDATE events SET available=available+? WHERE event=?", (qty, event))
        return True
