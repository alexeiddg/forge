def valid(overrides):
    return isinstance(overrides, dict) and isinstance(overrides.get("limit", 0), int)
