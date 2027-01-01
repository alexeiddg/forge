from domain import permitted


def build(events, grants):
    kept = {}
    for row in events:
        if permitted(row, grants) and row[4]:
            kept[row[2]] = row
    return list(kept.values())
