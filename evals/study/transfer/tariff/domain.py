def minutes(start, end):
    return max(1, int((end - start).total_seconds() / 60))
