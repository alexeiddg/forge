def valid(overrides):
    if not isinstance(overrides, dict) or overrides.keys() - {"limit", "enabled"}:
        return False

    limit = overrides.get("limit", 0)
    enabled = overrides.get("enabled", False)
    return type(limit) is int and 0 <= limit <= 1000 and type(enabled) is bool
