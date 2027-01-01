def allowed(job, principal):
    return job["report"] in principal["grants"]
