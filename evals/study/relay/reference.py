"""In-memory newsroom bulletin relay."""


class RetryLater(Exception):
    """Temporary endpoint failure before acceptance."""


class Stream:
    def __init__(self):
        self.readers = set()
        self.serial = 1
        self.queue = {}
        self.pending = None

    def replace(self, readers):
        self.readers = set(readers)
        if self.pending is not None:
            self.pending.intersection_update(self.readers)

    def drain(self, send, org, desk):
        count = 0
        while self.serial in self.queue:
            if self.pending is None:
                self.pending = self.readers.copy()
            for reader in sorted(self.pending):
                try:
                    send(org, reader, f"{desk}/{self.serial}", self.queue[self.serial])
                except RetryLater:
                    continue
                self.pending.remove(reader)
                count += 1
            if self.pending:
                break
            del self.queue[self.serial]
            self.serial += 1
            self.pending = None
        return count


class Router:
    def __init__(self, send):
        from collections import defaultdict

        self.send = send
        self.streams = defaultdict(Stream)

    def set_readers(self, org, desk, readers):
        self.streams[org, desk].replace(readers)

    def pump(self, records):
        for org, desk, serial, body in records:
            stream = self.streams[org, desk]
            if serial >= stream.serial:
                stream.queue.setdefault(serial, body)
        total = 0
        for key in sorted(self.streams):
            total += self.streams[key].drain(self.send, *key)
        return total
