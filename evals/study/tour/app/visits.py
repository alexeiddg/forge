def choose(options, budget):
    if type(budget) is not int or not 0 <= budget <= 1440:
        raise ValueError("invalid")
    seen = set()
    groups = {}
    for row in options:
        if type(row) is not tuple or len(row) != 4:
            raise ValueError("invalid")
        key, gallery, m, p = row
        if (
            not (
                all(type(x) is str and x.strip() for x in row[:2])
                and type(m) is int
                and m > 0
                and type(p) is int
                and p >= 0
            )
            or key in seen
        ):
            raise ValueError("invalid")
        seen.add(key)
        groups.setdefault(gallery, []).append((key, m, p))
    states = {0: (0, ())}
    for group in groups.values():
        prior = states.copy()
        for key, m, p in group:
            for used, (neg, ids) in list(prior.items()):
                cost = used + m
                if cost <= budget:
                    item = (neg - p, tuple(sorted((*ids, key))))
                    states[cost] = min(item, states.get(cost, item))
    neg, mins, ids = min((neg, k, ids) for k, (neg, ids) in states.items())
    return -neg, mins, ids
