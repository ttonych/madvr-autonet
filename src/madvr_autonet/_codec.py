"""Lossless madVR mcfg v1 codec. No filesystem or registry access."""

from __future__ import annotations

import re
import struct

from .errors import FormatError


HEADER = struct.Struct("<4sIq")
INT = struct.Struct("<i")


# The field order comes from the ImportProps implementations in mvrSettings64.dll.
# 's' maps single bytes to code points losslessly. 'w' counts UTF-16 bytes.
NODE = (
    ("type", "s"),
    ("id", "s"),
    ("name", "w"),
    ("tab", "s"),
    ("tab_version", "i"),
    ("tab_compatible", "i"),
    ("help", "w"),
    ("reserved", "x"),
)
LEAF = (("type", "s"), ("id", "s"), ("name", "s"), ("help", "w"), ("reserved", "x"))
NODE_PROPS = {
    ("device", 1): (("device_type", "s"),),
    ("id", 1): (("id_type", "s"), ("active", "?")),
    ("id", 2): (("id_type", "s"), ("active", "?"), ("render_target", "?")),
    ("profileRoot", 1): (),
    ("profile", 1): (),
    ("pc", 1): (("ip", "s"), ("pc_name", "w")),
    ("mad", 1): (("version_bytes", "8s"),),
}
VALUE_PROPS = {
    "integer": (("value", "i"), ("range", "s"), ("neutral", "i"), ("default", "i")),
    "boolean": (("value", "?"), ("neutral", "i"), ("default", "?")),
    "string": (("value", "w"), ("range", "w"), ("neutral", "w"), ("default", "w")),
    "binary": (("value", "x"), ("neutral", "x"), ("default", "x")),
}


class Reader:
    def __init__(self, data: bytes, start: int = 0, end: int | None = None):
        self.data = data
        self.start = self.pos = start
        self.end = len(data) if end is None else end

    def take(self, n: int) -> bytes:
        if n < 0 or n > self.end - self.pos:
            raise FormatError(f"0x{self.pos:x}: invalid size {n}, block ends at 0x{self.end:x}")
        self.pos += n
        return self.data[self.pos - n : self.pos]

    def integer(self) -> int:
        return INT.unpack(self.take(4))[0]

    def block(self) -> Reader:
        size = self.integer()
        if not 0 <= size <= self.end - self.pos:
            raise FormatError(f"0x{self.pos - 4:x}: block length {size} exceeds parent or is negative")
        self.pos += size
        return Reader(self.data, self.pos - size, self.pos)

    def finish(self) -> None:
        if self.pos != self.end:
            raise FormatError(f"0x{self.pos:x}: {self.end - self.pos} unconsumed bytes")

    def field(self, fmt: str):
        if fmt == "i":
            return self.integer()
        if fmt == "?":
            flag = self.take(1)[0]
            if flag > 1:
                raise FormatError(f"0x{self.pos - 1:x}: unexpected boolean {flag}")
            return bool(flag)
        if fmt == "8s":
            return self.take(8).hex()
        raw = self.take(self.integer())
        if fmt == "x":
            return raw.hex()
        try:
            return raw.decode("utf-16-le" if fmt == "w" else "latin-1")
        except UnicodeDecodeError as exc:
            raise FormatError(f"0x{self.pos - len(raw) + exc.start:x}: invalid UTF-16LE") from exc

    def fields(self, schema: tuple) -> dict:
        return {key: self.field(fmt) for key, fmt in schema}


def _properties(r: Reader, kind: str, leaf: bool) -> dict:
    known = kind in VALUE_PROPS if leaf else any(t == kind for t, _ in NODE_PROPS)
    if not known:
        return {"raw_hex": r.take(r.end - r.pos).hex()}
    props = {"text": r.field("w")} if leaf else {}
    version = r.integer()
    props["version"] = version
    supported = version == 1 if leaf else (kind, version) in NODE_PROPS
    if not supported:
        raise FormatError(f"0x{r.pos - 4:x}: unsupported {kind} property version {version}")
    schema = VALUE_PROPS[kind] if leaf else NODE_PROPS[kind, version]
    props.update(r.fields(schema))
    r.finish()
    return props


def _record(r: Reader, leaf: bool = False, depth: int = 0) -> dict:
    if depth > 64:
        raise FormatError(f"0x{r.pos:x}: excessive nesting")
    record = {"offset": r.pos, "size": r.end - r.pos, **r.fields(LEAF if leaf else NODE)}
    props = r.block()
    record["props_offset"] = props.start
    record["props_size"] = props.end - props.start
    record["props"] = _properties(props, record["type"], leaf)
    if not leaf:
        folders, values = r.integer(), r.integer()
        if min(folders, values) < 0 or folders + values > (r.end - r.pos) // 4:
            raise FormatError(f"0x{r.pos - 8:x}: invalid child counts ({folders}, {values})")
        record["folders"] = [_record(r.block(), False, depth + 1) for _ in range(folders)]
        record["values"] = [_record(r.block(), True, depth + 1) for _ in range(values)]
    r.finish()
    return record


def _block(raw: bytes) -> bytes:
    return INT.pack(len(raw)) + raw


def _pack_fields(obj: dict, schema: tuple) -> bytes:
    parts = []
    for name, fmt in schema:
        val = obj[name]
        if fmt in ("i", "?"):
            parts.append(struct.pack("<" + fmt, val))
        elif fmt == "8s":
            parts.append(bytes.fromhex(val))
        elif fmt == "x":
            parts.append(_block(bytes.fromhex(val)))
        else:
            parts.append(_block(val.encode("utf-16-le" if fmt == "w" else "latin-1")))
    return b"".join(parts)


def _rebuild(record: dict) -> bytes:
    """Recreate a record for verification without using the input bytes or offsets."""
    kind, props = record["type"], record["props"]
    leaf = "folders" not in record
    if "raw_hex" in props:
        raw = bytes.fromhex(props["raw_hex"])
    elif leaf:
        raw = _pack_fields(props, (("text", "w"), ("version", "i")) + VALUE_PROPS[kind])
    else:
        raw = INT.pack(props["version"]) + _pack_fields(props, NODE_PROPS[kind, props["version"]])
    data = _pack_fields(record, LEAF if leaf else NODE) + _block(raw)
    if not leaf:
        children, values = record["folders"], record["values"]
        data += struct.pack("<ii", len(children), len(values))
        data += b"".join(_block(_rebuild(child)) for child in children + values)
    return data


def walk(node: dict, parent: str = ""):
    """Yield the full ID path and record, in storage order, including folders."""
    path = parent + "/" + node["id"]
    yield path, node
    for group in ("folders", "values"):
        for item in node.get(group, ()):
            yield from walk(item, path)


def parse_settings(data: bytes) -> dict:
    reader = Reader(data)
    magic, version, revision = HEADER.unpack(reader.take(HEADER.size))
    if magic != b"mcfg" or version != 1:
        raise FormatError(f"0x0: unsupported settings header {magic!r}, version {version}")
    root = _record(reader)
    if HEADER.pack(magic, version, revision) + _rebuild(root) != data:
        raise FormatError("0x0: reconstructed bytes differ from input")
    return {"revision": revision, "root": root}


def setting(doc, path):
    hits = [row for key, row in walk(doc["root"]) if key == path and "folders" not in row]
    if len(hits) != 1:
        raise FormatError(f"Expected one exact setting path, found {len(hits)}: {path}")
    return hits[0]


def _scalar(record, text):
    kind = record["type"]
    domain = record["props"].get("range", "")
    if kind == "boolean":
        if text not in ("true", "false"):
            raise FormatError("Use true or false for a boolean")
        return text == "true", "+" if text == "true" else "-"
    if kind == "integer":
        if not re.fullmatch(r"-?[0-9]{1,10}", text):
            raise FormatError("Expected a decimal integer")
        value = int(text)
        bounds = re.fullmatch(r"(-?[0-9]+)\.\.(-?[0-9]+)", domain)
        if bounds:
            valid = int(bounds[1]) <= value <= int(bounds[2])
        elif re.fullmatch(r"-?[0-9]+(?:\|-?[0-9]+)+", domain):
            valid = str(value) in domain.split("|")
        else:
            raise FormatError("Integer without a recognized domain is read-only")
        if not valid or not -(2**31) <= value < 2**31:
            raise FormatError(f"Integer outside {domain}: {value}")
        return value, str(value)
    if kind == "string" and "|" in domain:
        if text not in domain.split("|"):
            raise FormatError(f"Expected one of {domain}")
        return text, text
    raise FormatError(f"Read-only {kind}: only booleans, bounded integers and choices can be set")


def edit_many(data, edits):
    """Build one mcfg from path -> (expected, requested) text pairs."""
    doc = parse_settings(data)
    changes = {}
    for path, (expected, new) in edits.items():
        record = setting(doc, path)
        props = record["props"]
        old = _scalar(record, expected)
        if (props["value"], props["text"]) != old:
            raise FormatError(
                f"{path}: expected {expected!r}, found {props['value']!r} (text {props['text']!r})"
            )
        wanted = _scalar(record, new)
        if old != wanted:
            changes[path] = old, wanted
            props.update(value=wanted[0], text=wanted[1])
    if not changes:
        return data
    header = data[: HEADER.size]
    candidate = header + _rebuild(doc["root"])
    checked = parse_settings(candidate)
    for path, (old, wanted) in changes.items():
        result = setting(checked, path)["props"]
        if (result["value"], result["text"]) != wanted:
            raise FormatError(f"{path}: rebuilt setting differs from requested value")
        result.update(value=old[0], text=old[1])
    if header + _rebuild(checked["root"]) != data:
        raise FormatError("Another setting would change")
    return candidate
