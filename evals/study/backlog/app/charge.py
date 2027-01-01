def quote(rows, rates):
    ledger = {}
    for row in rows:
        if type(row) is not tuple or len(row) != 6:
            raise ValueError("invalid")
        org, room, key, v, start, end = row
        if any(type(x) is not str or not x.strip() for x in (org, room, key)):
            raise ValueError("invalid")
        if type(v) is not int or v <= 0:
            raise ValueError("invalid")
        if not (
            start is None
            and end is None
            or type(start) is int
            and type(end) is int
            and 0 <= start < end
        ):
            raise ValueError("invalid")
        identity = (org, room, key)
        if identity not in ledger or ledger[identity][0] < v:
            ledger[identity] = (v, set())
        if ledger[identity][0] == v:
            ledger[identity][1].add((start, end))
    groups = {}
    for (org, room, _), (_, pairs) in ledger.items():
        if len(pairs) > 1:
            raise ValueError("conflict")
        start, end = pairs.pop()
        if start is not None:
            groups.setdefault((org, room), []).append((start, end))
    totals = {}
    for (org, room), intervals in groups.items():
        rate = rates.get((org, room))
        if type(rate) is not int or rate <= 0:
            raise ValueError("rate")
        elapsed = last = 0
        for start, end in sorted(intervals):
            elapsed += max(0, end - max(start, last))
            last = max(last, end)
        totals[org] = totals.get(org, 0) + (elapsed + 59999) // 60000 * rate
    return sorted(totals.items())
