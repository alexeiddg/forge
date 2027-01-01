from domain import allowed


def send(job, principal, fetch, publish, log):
    if not allowed(job, principal):
        return "denied"
    row = fetch(job["tenant"], job["report"])
    publish(row["tenant"], job["actor"], row["body"])
    log("sent")
    return "sent"
