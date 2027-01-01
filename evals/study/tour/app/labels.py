from codecs import getincrementaldecoder


def read(chunks):
    decoder = getincrementaldecoder("utf-8")()
    values = []
    part = []
    escaped = False

    def decode(data, final):
        try:
            return decoder.decode(data, final)
        except UnicodeDecodeError:
            raise ValueError("invalid") from None

    for block in chunks:
        if type(block) is not bytes:
            raise ValueError("invalid")
        for ch in decode(block, False):
            if ch == "\0":
                raise ValueError("invalid")
            if escaped:
                if ch not in "\\|":
                    raise ValueError("invalid")
                part.append(ch)
                escaped = False
            elif ch == "|":
                values.append("".join(part))
                part.clear()
            elif ch == "\\":
                escaped = True
            else:
                part.append(ch)
    decode(b"", True)
    if escaped:
        raise ValueError("invalid")
    if part:
        values.append("".join(part))
    return values
