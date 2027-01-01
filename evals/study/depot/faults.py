FAULTS = {
    "reserve": [
        ("tenant", "WHERE t=? AND req=?", "WHERE ? IS NOT NULL AND req=?"),
        (
            "lost_claim",
            "key, n)).rowcount\n                != 1",
            "key, n)).rowcount\n                < 0",
        ),
        ("subset", "if old != need:", "if any(old.get(k)!=v for k,v in need.items()):"),
    ],
    "materials": [
        ("cycle", "if parents:", "if any(total[k] for k in parents):"),
        (
            "precision",
            "(total[key] + size - 1) // size",
            "__import__('math').ceil(total[key] / size)",
        ),
        ("shared", "total[child] += lots * qty", "total[child] = max(total[child], lots * qty)"),
    ],
    "windows": [
        ("peak", "max(peak, excess)", "excess"),
        ("area", "area += (at - last) * excess", "area += (at - last) * max(excess,peak)"),
        (
            "duplicate",
            "for row in loads:",
            "seen=set()\n    for row in loads:\n        if type(row) is tuple and all(type(x) in (str, int) for x in row):\n            if row in seen: continue\n            seen.add(row)",
        ),
    ],
    "feed": [
        ("past", "or t != tenant", "or (type(n) is int and n>cursor and t != tenant)"),
        ("tombstone", "changes[key] = value", "if value is not None: changes[key] = value"),
        (
            "priority",
            "conflict |= pending.setdefault(n, (key, value)) != (key, value)",
            'if pending.setdefault(n, (key, value)) != (key, value): raise ValueError("conflict")',
        ),
    ],
}
