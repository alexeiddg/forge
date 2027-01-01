import json

from domain import valid


class Settings:
    def __init__(self, defaults):
        self.defaults = defaults
        self.profiles = {}

    def reload(self, raw):
        for name, row in json.loads(raw).items():
            if not valid(row):
                raise ValueError(str(row))
            self.profiles[name] = row
        return len(self.profiles)

    def effective(self, profile):
        row = self.profiles.get(profile, {})
        return {k: row.get(k) or v for k, v in self.defaults.items()}
