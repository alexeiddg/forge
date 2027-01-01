from datetime import UTC, datetime, timedelta


def instant(value):
    if not isinstance(value, datetime):
        raise ValueError("Expected a datetime")
    try:
        if value.utcoffset() is None:
            raise ValueError("Expected an aware datetime")
        return value.astimezone(UTC)
    except (TypeError, OverflowError) as error:
        raise ValueError("Invalid timezone offset") from error


def interval(start, end):
    start, end = instant(start), instant(end)
    if end <= start:
        raise ValueError("Expected a positive duration")
    return start, end


def rounded_minutes(duration):
    whole, remainder = divmod(duration, timedelta(minutes=1))
    return whole + bool(remainder)


def minutes(start, end):
    start, end = interval(start, end)
    return rounded_minutes(end - start)
