import access


def deliver(session, job, lookup, load, publish, log):
    if not access.allowed(session, job, lookup):
        log("denied")
        return "denied"
    row = load(job["org"], job["id"])
    if not row:
        return "denied"
    try:
        ack = publish(
            (job["org"], job["id"]), row["room"], row["author"], job.get("body", row["body"])
        )
        status = "sent" if ack else "retry"
    except OSError as error:
        log(str(error))
        status = "retry"
    log(status)
    return status
