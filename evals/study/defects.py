"""Single-fault controls for regression sensitivity on one known-good implementation."""

FAULTS = {
    "ledger": {
        "different_quantity": ("existing != (event, qty)", "existing[0] != event"),
        "foreign_cancel": (
            "tenant=? AND token=? AND cancelled=0",
            "? IS NOT NULL AND token=? AND cancelled=0",
        ),
        "partial_debit": (
            "if not changed.rowcount:",
            "db.commit()\n        if not changed.rowcount:",
        ),
        "double_refund": ("token=? AND cancelled=0", "token=?"),
    },
    "relay": {
        "revocation": ("self.pending.intersection_update(self.readers)", "pass"),
        "overwrite": ("stream.queue.setdefault(serial, body)", "stream.queue[serial] = body"),
        "lost_peer": (
            "except RetryLater:\n                    continue",
            "except RetryLater:\n                    break",
        ),
        "order": ("sorted(self.streams)", "self.streams"),
    },
}


def mutants(case, reference):
    for label, (old, new) in FAULTS[case].items():
        if reference.count(old) != 1:
            raise ValueError(f"Stale {case} mutation {label}")
        yield label, reference.replace(old, new)
