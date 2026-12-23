import gzip
import json


def archive_rows(path):
    """Read a strict JSON array in bounded chunks, including the gzip trailer."""
    decoder = json.JSONDecoder()
    with gzip.open(path, "rt", encoding="utf-8") as src:
        buf, pos, eof = "", 0, False

        def refill():
            nonlocal buf, pos, eof
            chunk = src.read(1 << 20)
            buf, pos, eof = buf[pos:] + chunk, 0, not chunk

        def token():
            nonlocal pos
            while True:
                while pos < len(buf) and buf[pos] in " \t\n\r":
                    pos += 1
                if pos < len(buf):
                    return buf[pos]
                if eof:
                    return ""
                refill()

        if token() != "[":
            raise ValueError(f"{path.name}: expected array")
        pos += 1
        while True:
            if token() != "{":
                raise ValueError(f"{path.name}: missing sale")
            while True:
                try:
                    row, pos = decoder.raw_decode(buf, pos)
                    break
                except json.JSONDecodeError:
                    if eof or len(buf) - pos > (4 << 20):
                        raise
                    refill()
            if not isinstance(row.get("card"), str) or not row["card"].strip():
                raise ValueError(f"{path.name}: missing card")
            yield row
            sep = token()
            pos += 1
            if sep == "]":
                if token():
                    raise ValueError(f"{path.name}: trailing content")
                return
            if sep != ",":
                raise ValueError(f"{path.name}: invalid separator")
