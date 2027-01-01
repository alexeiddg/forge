import sqlite3
from contextlib import closing


def apply(path, org, rows):
    count = 0
    with closing(sqlite3.connect(path)) as db, db:
        for row in rows:
            key = row["id"]
            if not row["body"]:
                db.execute("DELETE FROM events WHERE org=? AND id=?", (org, key))
            else:
                db.execute(
                    "INSERT OR REPLACE INTO events VALUES(?,?,?,?)",
                    (org, key, row["version"], row["body"]),
                )
            count += 1
            db.commit()
    return count
