def choose(options, budget):
    found = []
    duration = score = 0
    for key, _group, minutes, points in options:
        if duration + minutes <= budget:
            found.append(key)
            duration += minutes
            score += points
    return score, duration, tuple(found)
