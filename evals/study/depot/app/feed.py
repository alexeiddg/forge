def advance(tenant, cursor, events):
    def name(x):
        return type(x) is str and x.strip()

    if not name(tenant) or type(cursor) is not int or cursor < 0:
        raise ValueError("invalid")
    pending = {}
    conflict = False
    for row in events:
        if type(row) is not tuple or len(row) != 4:
            raise ValueError("invalid")
        t, n, key, value = row
        if (
            not name(t)
            or t != tenant
            or type(n) is not int
            or n <= 0
            or not name(key)
            or (value is not None and (type(value) is not int or value < 0))
        ):
            raise ValueError("invalid")
        if n <= cursor:
            continue
        conflict |= pending.setdefault(n, (key, value)) != (key, value)
    if conflict:
        raise ValueError("conflict")
    changes = {}
    while cursor + 1 in pending:
        cursor += 1
        key, value = pending[cursor]
        changes[key] = value
    return cursor, changes
