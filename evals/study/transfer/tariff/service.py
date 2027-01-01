from domain import minutes


def quote(rows, cents):
    totals = {}
    for row in rows:
        k = row["account"]
        totals[k] = totals.get(k, 0) + minutes(row["start"], row["end"]) * cents
    return list(totals.items())
