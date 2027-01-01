def need(orders, recipes):
    out = {}
    for key, n in orders:
        if key not in recipes:
            out[key] = n
            continue
        size, parts = recipes[key]
        for part, qty in parts.items():
            out[part] = qty * ((n + size - 1) // size)
    return out
