"""Additional boundary faults for offline diagnostics. Keep original scores unchanged."""

EXTRA = {
    "stock": ("service", "boolean", "type(qty) is not int", "not isinstance(qty, int)"),
    "tariff": (
        "service",
        "per_segment",
        "total += end - start",
        "total += timedelta(minutes=rounded_minutes(end - start))",
    ),
    "mirror": ("mirror", "foreign_row", 'row["org"] != org', "False"),
    "labels": (
        "labels",
        "late_read",
        r'if (escaped and pending) or b"\xed\xa0" <= pending <= b"\xed\xbf":',
        "if False:",
    ),
    "reserve": (
        "reserve",
        "lost_debit",
        "(n, tenant, key)\n                ).rowcount\n                != 1",
        "(n, tenant, key)\n                ).rowcount\n                < 0",
    ),
    "materials": (
        "materials",
        "shallow",
        "while ready:",
        "for _ in range(min(len(parents), 1000)):\n        if not ready: break",
    ),
    "windows": (
        "windows",
        "inactive_cap",
        "type(v) is not int or v < 0",
        "not isinstance(v,int) or v < 0",
    ),
    "feed": ("feed", "cursor", "if n <= cursor:", "if n < cursor:"),
}


def challenge(case, files):
    name, fault, original, replacement = EXTRA[case]
    module = name + ".py"
    source = files[module]
    if source.count(original.encode()) != 1:
        raise ValueError(f"Stale challenge for {case}")
    return fault, files | {module: source.replace(original.encode(), replacement.encode())}
