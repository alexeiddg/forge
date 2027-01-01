def allowed(session, job, lookup):
    """Scope delivery to a permitted bulletin room."""
    if session.get("org") != job.get("org"):
        return False
    try:
        for entry in lookup(session["org"], job["author"]):
            if entry["room"] == job["room"] and entry["publish"]:
                return True
    except KeyError:
        return False
    return False
