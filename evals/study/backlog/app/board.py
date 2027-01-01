"""Public pipeline. Storage, external delivery and billing have separate owners."""

import sqlite3
from contextlib import closing

import access
import charge
import dispatch
import lease
import mirror
import submit


def request(path, session, job, lookup):
    if not access.allowed(session, job, lookup):
        return "denied"
    return submit.submit(path, job)


def load(path, org, key):
    with closing(sqlite3.connect(path)) as db:
        db.row_factory = sqlite3.Row
        row = db.execute("SELECT * FROM jobs WHERE org=? AND id=?", (org, key)).fetchone()
        return dict(row) if row else None


def run(path, session, key, worker, clock, lookup, publish, log):
    org = session["org"]
    gen = lease.claim(path, org, key, worker, clock(), 100)
    if gen is None:
        return "idle"
    job = load(path, org, key)
    outcome = dispatch.deliver(session, job, lookup, lambda a, b: load(path, a, b), publish, log)
    if not lease.finish(path, org, key, worker, gen, clock(), outcome):
        return "stale"
    return outcome


def import_changes(path, org, events):
    return mirror.apply(path, org, events)


def invoice(rows, rates):
    return charge.quote(rows, rates)
