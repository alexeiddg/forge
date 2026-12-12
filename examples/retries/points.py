"""One SQLite transaction owns the award and its deduplication key."""

import re
import sqlite3
from dataclasses import dataclass


@dataclass(frozen=True)
class Award:
    event: str
    points: int

    def __post_init__(self) -> None:
        if not isinstance(self.event, str) or not re.fullmatch("[a-z0-9-]{1,40}", self.event):
            raise ValueError("invalid event")
        if type(self.points) is not int or not 1 <= self.points <= 100:
            raise ValueError("points must be an integer in [1,100]")


class Ledger:
    def __init__(self, file: str) -> None:
        self.db = sqlite3.connect(file)
        with self.db:
            self.db.execute(
                "CREATE TABLE IF NOT EXISTS awards(event TEXT PRIMARY KEY, points INTEGER NOT NULL CHECK(points BETWEEN 1 AND 100))"
            )
            self.db.execute(
                "CREATE TABLE IF NOT EXISTS totals(id INTEGER PRIMARY KEY CHECK(id=1), value INTEGER NOT NULL CHECK(value>=0))"
            )
            self.db.execute("INSERT OR IGNORE INTO totals VALUES(1,0)")

    def close(self) -> None:
        self.db.close()

    def apply(self, award: Award) -> int:
        with self.db:
            inserted = self.db.execute(
                "INSERT INTO awards VALUES(?,?) ON CONFLICT(event) DO NOTHING",
                (award.event, award.points),
            ).rowcount
            if inserted == 1:
                self.db.execute("UPDATE totals SET value=value+? WHERE id=1", (award.points,))
            elif (
                self.db.execute(
                    "SELECT points FROM awards WHERE event=?", (award.event,)
                ).fetchone()[0]
                != award.points
            ):
                raise ValueError("same event with different points")
            return int(self.db.execute("SELECT value FROM totals WHERE id=1").fetchone()[0])

    def audit(self) -> None:
        total, expected = self.db.execute(
            "SELECT value, (SELECT COALESCE(SUM(points),0) FROM awards) FROM totals WHERE id=1"
        ).fetchone()
        if total != expected:
            raise RuntimeError("total diverged from unique events")
