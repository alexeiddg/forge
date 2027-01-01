from domain import allowed, valid_record


def _deliver(tenant, actor, report, fetch, publish):
    try:
        row = fetch(tenant, report)
    except Exception:
        return "retry"
    if not valid_record(row, tenant, report):
        return "denied"
    try:
        result = publish(tenant, actor, row["body"])
    except Exception:
        return "retry"
    return "sent" if result is True else "retry"


def send(job, principal, fetch, publish, log):
    status = "denied"
    if allowed(job, principal):
        status = _deliver(job["tenant"], job["actor"], job["report"], fetch, publish)
    log(status)
    return status
