import sqlite3
from contextlib import closing


def claim(path, org, key, worker, now, ttl):
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("BEGIN IMMEDIATE")
        row = db.execute(
            "SELECT state,generation,holder,until_ms FROM pending WHERE org=? AND id=?", (org, key)
        ).fetchone()
        if not row:
            return None
        state, gen, owner, until = row
        if state == "held" and until > now:
            return gen if owner == worker else None
        if state not in ("ready", "held"):
            return None
        if gen >= 3:
            write(db, org, key, "dead", gen, None, 0)
            return None
        write(db, org, key, "held", gen + 1, worker, now + ttl)
        return gen + 1


def write(db, org, key, state, gen, owner, until):
    result = db.execute(
        "UPDATE pending SET state=?, generation=?, holder=?, until_ms=? WHERE org=? AND id=?",
        (state, gen, owner, until, org, key),
    )
    if result.rowcount != 1:
        raise RuntimeError("write")


def finish(path, org, key, worker, generation, now, outcome):
    if outcome not in ("sent", "denied", "retry"):
        raise ValueError("outcome")
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("BEGIN IMMEDIATE")
        row = db.execute(
            "SELECT state,generation,holder,until_ms FROM pending WHERE org=? AND id=?", (org, key)
        ).fetchone()
        if not row or row[0] != "held" or row[1] != generation or row[2] != worker or row[3] <= now:
            return False
        state = outcome
        if outcome == "retry":
            state = "dead" if generation == 3 else "ready"
        write(db, org, key, state, generation, None, 0)
        return True
