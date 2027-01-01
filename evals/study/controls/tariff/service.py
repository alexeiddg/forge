from datetime import timedelta

from domain import interval, rounded_minutes


def billed_minutes(intervals):
    intervals.sort()
    total = timedelta()
    start, end = intervals[0]
    for left, right in intervals[1:]:
        if left > end:
            total += end - start
            start = left
        end = max(end, right)
    return rounded_minutes(total + (end - start))


def quote(rows, cents):
    if type(cents) is not int or cents <= 0:
        raise ValueError("Expected positive integer cents")
    accounts = {}
    try:
        for row in rows:
            if not isinstance(row, dict):
                raise ValueError("Expected a dictionary")
            account = row.get("account")
            if not isinstance(account, str) or not account:
                raise ValueError("Expected a nonempty account")
            pair = interval(row.get("start"), row.get("end"))
            accounts.setdefault(account, []).append(pair)
    except TypeError as error:
        raise ValueError("Invalid invoice rows") from error
    return [(name, billed_minutes(accounts[name]) * cents) for name in sorted(accounts)]
