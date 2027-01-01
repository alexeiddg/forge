from domain import permitted


def build(events, grants):
    latest = {}
    for row in events:
        if not permitted(row, grants):
            continue
        key = row[:3]
        if key not in latest or row[3] > latest[key][0]:
            latest[key] = (row[3], set())
        if row[3] == latest[key][0]:
            latest[key][1].add(row[4])
    result = []
    for key, (rev, texts) in sorted(latest.items()):
        if len(texts) > 1:
            raise ValueError("conflict")
        text = texts.pop()
        if text is not None:
            result.append((*key, rev, text))
    return result
