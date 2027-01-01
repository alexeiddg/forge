from collections import Counter, deque


def need(orders, recipes):
    def name(x):
        return type(x) is str and x.strip()

    def pair(row):
        if type(row) is not tuple or len(row) != 2:
            raise ValueError("invalid")
        return row

    def count(n):
        if type(n) is not int or n <= 0:
            raise ValueError("invalid")
        return n

    parents = Counter()
    for key, data in recipes.items():
        size, components = pair(data)
        count(size)
        if not name(key) or type(components) is not dict or not components:
            raise ValueError("invalid")
        parents[key] += 0
        for child, qty in components.items():
            if not name(child):
                raise ValueError("invalid")
            count(qty)
            parents[child] += 1
    total = Counter()
    for order in orders:
        key, qty = pair(order)
        if not name(key):
            raise ValueError("invalid")
        total[key] += count(qty)
    ready = deque(k for k in parents if not parents[k])
    while ready:
        key = ready.popleft()
        del parents[key]
        if key not in recipes:
            continue
        size, components = recipes[key]
        lots = (total[key] + size - 1) // size
        for child, qty in components.items():
            total[child] += lots * qty
            parents[child] -= 1
            if not parents[child]:
                ready.append(child)
    if parents:
        raise ValueError("invalid")
    return {k: n for k, n in total.items() if n and k not in recipes}
