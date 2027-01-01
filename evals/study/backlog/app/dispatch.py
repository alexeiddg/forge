import access


def deliver(session, job, lookup, load, publish, log):
    def result(status):
        log(status)
        return status

    if not access.allowed(session, job, lookup):
        return result("denied")
    org, key, room, author = (job[x] for x in ("org", "id", "room", "author"))
    try:
        row = load(org, key)
    except Exception:
        return result("retry")
    fields = ("org", "id", "room", "author")
    if (
        type(row) is not dict
        or any(row.get(k) != job[k] for k in fields)
        or type(row.get("body")) is not str
    ):
        return result("denied")
    if not access.allowed(session, job, lookup):
        return result("denied")
    try:
        ack = publish((org, key), room, author, row["body"])
    except Exception:
        return result("retry")
    return result("sent" if ack is True else "retry")
