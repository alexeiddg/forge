"""Shared repository for a local bulletin service. One SQLite file per installation."""

import sqlite3
from contextlib import closing


def init(path):
    with closing(sqlite3.connect(path)) as db:
        db.executescript("""
        CREATE TABLE slots(org TEXT, room TEXT, left_count INTEGER, PRIMARY KEY(org,room));
        CREATE TABLE jobs(org TEXT, id TEXT, room TEXT, author TEXT, cost INTEGER, body TEXT,
                         PRIMARY KEY(org,id));
        CREATE TABLE pending(org TEXT, id TEXT, generation INTEGER, holder TEXT, until_ms INTEGER,
                             state TEXT, PRIMARY KEY(org,id));
        CREATE TABLE events(org TEXT, id TEXT, version INTEGER, body TEXT, PRIMARY KEY(org,id));
        """)
