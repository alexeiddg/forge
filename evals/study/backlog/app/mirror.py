import sqlite3
from contextlib import closing


def apply(path, org, rows):
    winners = {}
    for row in rows:
        if type(row) is not dict or not all(
            type(row.get(k)) is str and row[k].strip() for k in ("org", "id")
        ):
            raise ValueError("invalid")
        if (
            row["org"] != org
            or type(row.get("version")) is not int
            or not 1 <= row["version"] <= 10**9
        ):
            raise ValueError("invalid")
        if "body" not in row or type(row["body"]) not in (str, type(None)):
            raise ValueError("invalid")
        key, v = row["id"], row["version"]
        if key not in winners or v > winners[key][0]:
            winners[key] = (v, set())
        if v == winners[key][0]:
            winners[key][1].add(row["body"])
    changes = 0
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("BEGIN IMMEDIATE")
        for key, (v, values) in winners.items():
            old = db.execute(
                "SELECT version,body FROM events WHERE org=? AND id=?", (org, key)
            ).fetchone()
            if old and old[0] > v:
                continue
            if old and old[0] == v:
                values.add(old[1])
            if len(values) > 1:
                raise ValueError("conflict")
            if old and old[0] == v:
                continue
            sql = "INSERT INTO events VALUES(?,?,?,?) ON CONFLICT(org,id) DO UPDATE SET version=excluded.version,body=excluded.body"
            if db.execute(sql, (org, key, v, values.pop())).rowcount != 1:
                raise RuntimeError("write")
            changes += 1
    return changes
