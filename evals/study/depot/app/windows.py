from collections import Counter


def over(loads, caps):
    def name(x):
        return type(x) is str and x.strip()

    if any(not name(k) or type(v) is not int or v < 0 for k, v in caps.items()):
        raise ValueError("invalid")
    deltas = {k: Counter() for k in caps}
    for row in loads:
        if type(row) is not tuple or len(row) != 4:
            raise ValueError("invalid")
        k, a, b, n = row
        if (
            not name(k)
            or k not in caps
            or any(type(v) is not int for v in (a, b, n))
            or a >= b
            or n <= 0
        ):
            raise ValueError("invalid")
        deltas[k][a] += n
        deltas[k][b] -= n
    result = []
    for key in sorted(caps):
        excess = -caps[key]
        start = None
        last = peak = area = 0
        for at, delta in sorted(deltas[key].items()):
            if excess > 0:
                area += (at - last) * excess
            excess += delta
            if excess > 0:
                if start is None:
                    start = at
                peak = max(peak, excess)
            elif start is not None:
                result.append((key, start, at, peak, area))
                start = None
                peak = area = 0
            last = at
    return result
