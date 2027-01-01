import sqlite3
from contextlib import closing


def submit(path, job):
    org, key, room = job["org"], job["id"], job["room"]
    with closing(sqlite3.connect(path)) as db, db:
        if db.execute("SELECT 1 FROM jobs WHERE id=?", (key,)).fetchone():
            return "known"
        spent = db.execute(
            "UPDATE slots SET left_count=left_count-? WHERE org=? AND room=? AND left_count>=?",
            (job["cost"], org, room, job["cost"]),
        )
        if not spent.rowcount:
            return "full"
        db.execute(
            "INSERT INTO jobs VALUES(?,?,?,?,?,?)",
            (org, key, room, job["author"], job["cost"], job["body"]),
        )
        db.commit()
        db.execute("INSERT INTO pending VALUES (?,?,0,NULL,0,'ready')", (org, key))
        return "queued"
