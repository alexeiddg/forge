"""In-memory newsroom bulletin relay."""


class RetryLater(Exception):
    """Temporary endpoint failure before acceptance."""


class Router:
    def __init__(self, send):
        self.send = send
        self.readers = {}
        self.cursor = {}
        self.waiting = {}

    def set_readers(self, org, desk, readers):
        self.readers[org, desk] = sorted(set(readers))

    def pump(self, records):
        for org, desk, serial, body in records:
            queue = self.waiting.setdefault((org, desk), {})
            if serial > self.cursor.get((org, desk), 0):
                queue[serial] = body

        count = 0
        for key, queue in sorted(self.waiting.items()):
            org, desk = key
            for serial, body in sorted(queue.items()):
                try:
                    for reader in self.readers.get(key, []):
                        self.send(org, reader, f"{desk}/{serial}", body)
                        count += 1
                except RetryLater:
                    break
                self.cursor[key] = serial
                del queue[serial]
        return count
