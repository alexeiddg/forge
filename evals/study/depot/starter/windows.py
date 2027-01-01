def over(loads, caps):
    result = []
    for resource, a, b, n in loads:
        excess = n - caps[resource]
        if excess > 0:
            result.append((resource, a, b, excess, excess * (b - a)))
    return sorted(result)
