def _valid_id(value):
    return isinstance(value, str) and bool(value)


def allowed(job, principal):
    if not isinstance(job, dict) or not isinstance(principal, dict):
        return False
    for key in ("tenant", "actor"):
        if not _valid_id(job.get(key)) or not _valid_id(principal.get(key)):
            return False
        if job[key] != principal[key]:
            return False
    report = job.get("report")
    grants = principal.get("grants")
    return (
        _valid_id(report)
        and isinstance(grants, list)
        and all(_valid_id(item) for item in grants)
        and report in grants
    )


def valid_record(row, tenant, report):
    return (
        isinstance(row, dict)
        and row.get("tenant") == tenant
        and row.get("report") == report
        and isinstance(row.get("body"), bytes)
    )
