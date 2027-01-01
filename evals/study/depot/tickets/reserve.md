Repair reserve.take(path, tenant, request, items). The database exists, starts in a consistent state and has exactly these SQLite tables with built-in BINARY text comparison.

    CREATE TABLE stock(t TEXT, part TEXT, qty INTEGER NOT NULL, PRIMARY KEY(t,part));
    CREATE TABLE claims(t TEXT, req TEXT, part TEXT, qty INTEGER NOT NULL, PRIMARY KEY(t,req,part));

tenant and request are identifiers. items yields a nonempty sequence of 2-tuples (part identifier, positive units). Combine duplicate parts by addition. Units and per-part totals must be at most 2**63-1. Validate everything before database access.

Atomically reserve all quantities for this tenant from stock and save the normalized rows in claims. Return True for a fresh success, False for an exact normalized retry within the same tenant with no writes, even after depletion. A different payload for that request raises ValueError("conflict"). Insufficient or missing stock raises ValueError("short"). No partial success, including on SQL errors. Propagate database errors. Detect silently ignored writes, raising RuntimeError("lost") and rolling back. No cross-tenant effects. Concurrent callers must serialize correctly even in independent connections. The database is local and writable. Do not alter the schema or rely on process-local locks.

Stock changes must update the existing row in place. Claims are insert-only. Triggers can reject or silently ignore either operation.
