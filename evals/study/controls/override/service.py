import json

from domain import valid


def _unique_fields(pairs):
    fields = {}
    for key, value in pairs:
        if key in fields:
            raise ValueError("Duplicate field")
        fields[key] = value
    return fields


class Settings:
    def __init__(self, defaults):
        self.defaults = defaults.copy()
        self.profiles = {}

    def reload(self, raw):
        if not isinstance(raw, bytes):
            raise ValueError("Expected settings as UTF-8 bytes")

        try:
            profiles = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique_fields)
            if not isinstance(profiles, dict):
                raise ValueError
            for name, row in profiles.items():
                if not name or not valid(row):
                    raise ValueError
                # Escaped lone surrogates can survive JSON decoding.
                name.encode("utf-8")
        except (ValueError, RecursionError):
            raise ValueError("Invalid settings document") from None

        self.profiles = profiles
        return len(profiles)

    def effective(self, profile):
        return {**self.defaults, **self.profiles.get(profile, {})}
