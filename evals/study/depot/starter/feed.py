def advance(tenant, cursor, events):
    changes = {}
    for _t, n, key, value in events:
        if n > cursor:
            changes[key] = value
            cursor = n
    return cursor, changes
