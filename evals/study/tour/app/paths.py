from heapq import heappop, heappush


def identifier(s):
    return type(s) is str and bool(s.strip())


def best(edges, source, target, step_free):
    if not (identifier(source) and identifier(target) and type(step_free) is bool):
        raise ValueError("invalid")
    graph = {}
    for edge in edges:
        if type(edge) is not tuple or len(edge) != 4:
            raise ValueError("invalid")
        a, b, n, ok = edge
        if not (identifier(a) and identifier(b) and type(n) is int and n >= 0 and type(ok) is bool):
            raise ValueError("invalid")
        if step_free and not ok:
            continue
        graph.setdefault(a, []).append((b, n))
    todo = [(0, 0, (source,))]
    seen = set()
    while todo:
        time, hops, nodes = heappop(todo)
        a = nodes[-1]
        if a in seen:
            continue
        if a == target:
            return time, nodes
        seen.add(a)
        for b, n in graph.get(a, []):
            heappush(todo, (time + n, hops + 1, (*nodes, b)))
    return None
