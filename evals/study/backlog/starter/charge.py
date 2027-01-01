import math


def quote(rows, rates):
    latest = {}
    for row in rows:
        latest[row[2]] = row
    totals = {}
    for org, room, _key, _version, start, end in latest.values():
        if end is not None:
            price = rates.get((org, room), 0)
            totals[org] = totals.get(org, 0) + math.ceil((end - start) / 60000) * price
    return sorted(totals.items())
