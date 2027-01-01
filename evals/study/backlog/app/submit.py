import sqlite3
from contextlib import closing


def submit(path, job):
    keys = ("org", "id", "room", "author", "cost", "body")
    if type(job) is not dict or not all(
        type(job.get(k)) is str and job[k].strip() for k in keys[:4]
    ):
        raise ValueError("invalid")
    if (
        type(job.get("cost")) is not int
        or not 1 <= job["cost"] <= 100
        or type(job.get("body")) is not str
    ):
        raise ValueError("invalid")
    org, key, room, author, cost, body = (job[k] for k in keys)
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("BEGIN IMMEDIATE")
        prior = db.execute(
            "SELECT room,author,cost,body FROM jobs WHERE org=? AND id=?", (org, key)
        ).fetchone()
        if prior is not None:
            if prior != (room, author, cost, body):
                raise ValueError("conflict")
            return "known"
        row = db.execute(
            "SELECT left_count FROM slots WHERE org=? AND room=?", (org, room)
        ).fetchone()
        if not row or type(row[0]) is not int or not 0 <= row[0] <= 100:
            raise RuntimeError("invalid capacity")
        if row[0] < cost:
            return "full"
        commands = [
            ("UPDATE slots SET left_count=left_count-? WHERE org=? AND room=?", (cost, org, room)),
            ("INSERT INTO jobs VALUES(?,?,?,?,?,?)", (org, key, room, author, cost, body)),
            ("INSERT INTO pending VALUES(?,?,0,NULL,0,'ready')", (org, key)),
        ]
        for sql, args in commands:
            if db.execute(sql, args).rowcount != 1:
                raise RuntimeError("write")
        return "queued"
