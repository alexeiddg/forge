import sqlite3
from contextlib import closing


def claim(path, org, key, worker, now, ttl):
    with closing(sqlite3.connect(path)) as db, db:
        item = db.execute(
            "SELECT state,generation,holder,until_ms FROM pending WHERE org=? AND id=?", (org, key)
        ).fetchone()
        if item is None or item[0] in ("sent", "dead"):
            return None
        if item[2] and item[2] != worker and item[3] >= now:
            return None
        token = item[1] + 1
        db.execute(
            "UPDATE pending SET holder=?, generation=?, until_ms=?, state='held' WHERE org=? AND id=?",
            (worker, token, now + ttl, org, key),
        )
        return token


def finish(path, org, key, worker, generation, now, outcome):
    with closing(sqlite3.connect(path)) as db, db:
        next_state = "ready" if outcome == "retry" else outcome
        return (
            db.execute(
                "UPDATE pending SET holder=NULL, state=? WHERE id=? AND holder=?",
                (next_state, key, worker),
            ).rowcount
            > 0
        )
