def best(edges, source, target, step_free):
    for start, end, cost, _ok in edges:
        if start == source and end == target:
            return cost, (start, end)
    return None
