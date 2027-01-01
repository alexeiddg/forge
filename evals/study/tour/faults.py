FAULTS = {
    "paths": [
        ("barrier", "step_free and not ok", "False"),
        (
            "parallel",
            "graph.setdefault(a, []).append((b, n))",
            "graph[a] = [(v,w) for v,w in graph.get(a,[]) if v!=b] + [(b,n)]",
        ),
        ("hops", "hops + 1", "hops"),
    ],
    "labels": [
        ("split", "decode(block, False)", "decode(block, True)"),
        (
            "empty",
            'values.append("".join(part))\n                part.clear()',
            'if part: values.append("".join(part))\n                part.clear()',
        ),
        ("partial", 'decode(b"", True)', "pass"),
    ],
    "visits": [
        ("group", "groups.setdefault(gallery, [])", "groups.setdefault(key, [])"),
        (
            "time",
            "min((neg, k, ids) for k, (neg, ids) in states.items())",
            "min(((neg,k,ids) for k,(neg,ids) in states.items()),key=lambda r:(r[0],r[2],r[1]))",
        ),
        ("duplicates", "or key in seen", "or False"),
    ],
}
