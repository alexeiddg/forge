def identifier(value):
    return type(value) is str and bool(value.strip())


def allowed(session, job, lookup):
    if type(session) is not dict or type(job) is not dict:
        return False
    fields = ("org", "author", "room", "id")
    if not all(identifier(job.get(field)) for field in fields):
        return False
    org, actor, room = job["org"], job["author"], job["room"]
    if session.get("org") != org or session.get("actor") != actor:
        return False
    try:
        entries = lookup(org, actor)
    except Exception:
        return False
    if type(entries) is not list:
        return False
    answer = False
    for row in entries:
        if type(row) is not dict or not all(
            identifier(row.get(k)) for k in ("org", "actor", "room")
        ):
            return False
        if type(row.get("publish")) is not bool:
            return False
        if (row["org"], row["actor"], row["room"]) == (org, actor, room):
            if not row["publish"]:
                return False
            answer = True
    return answer
