"""Immutable views of one GetSettings result. Looking up fields performs no I/O."""

from __future__ import annotations

import re
from collections import Counter
from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import TypeAlias

from . import _codec
from .errors import FormatError, IdentityError, SettingError

Scalar: TypeAlias = int | bool | str
Value: TypeAlias = Scalar | bytes
_GLOBAL = ("/root/rendering/", "/root/processing/", "/root/scalingParent/")


@dataclass(frozen=True, slots=True)
class Renderer:
    player: str
    pid: int
    instance: int
    monitor: str
    gpu: str
    version: str
    simulated: bool


@dataclass(frozen=True, slots=True)
class Display:
    id: str
    name: str
    path: str
    active: bool
    render_target: bool


@dataclass(frozen=True, slots=True)
class Setting:
    """Editable describes the field, not permission to write on a connection."""

    path: str
    id: str
    name: str
    kind: str
    value: Value = field(repr=False)
    default: Value | None = field(repr=False)
    domain: str
    read_only_reason: str | None

    @property
    def editable(self) -> bool:
        return self.read_only_reason is None

    @property
    def bounds(self) -> tuple[int, int] | None:
        if self.kind == "integer" and re.fullmatch(r"-?\d+\.\.-?\d+", self.domain):
            low, high = self.domain.split("..")
            return int(low), int(high)
        return None

    @property
    def choices(self) -> tuple[Scalar, ...]:
        if self.kind == "boolean":
            return (False, True)
        if self.kind == "integer" and re.fullmatch(r"-?\d+(?:\|-?\d+)+", self.domain):
            return tuple(int(x) for x in self.domain.split("|"))
        if self.kind == "string" and "|" in self.domain:
            return tuple(self.domain.split("|"))
        return ()


@dataclass(frozen=True, slots=True)
class Change:
    path: str
    before: Scalar
    after: Scalar


def _text(value: Scalar) -> str:
    return str(value).lower() if isinstance(value, bool) else str(value)


def _target(displays: tuple[Display, ...], monitor: str) -> tuple[Display | None, str | None]:
    # Import may clear render_target. Only a single active display is a safe fallback.
    targets = [d for d in displays if d.render_target] or [d for d in displays if d.active]
    if not monitor:
        return None, "AutoNet Hello did not identify a monitor"
    if len(targets) != 1:
        return None, f"Expected one target or fallback active display, found {len(targets)}"
    d = targets[0]
    if not d.active:
        return None, f"render_target is inactive ({d.name!r}); AutoNet monitor is {monitor!r}"
    if d.name != monitor:
        return None, f"Display {d.name!r} differs from AutoNet monitor {monitor!r}"
    if not d.id or "/" in d.id or sum(other.id == d.id for other in displays) != 1:
        return None, "Invalid or duplicate display ID"
    return d, None


def _display(path: str, row: dict) -> Display:
    identities = [node["props"] for node in row["folders"] if node["type"] == "id"]
    return Display(
        row["id"],
        row["name"],
        path,
        any(p["active"] for p in identities),
        any(p.get("render_target") for p in identities),
    )


def _restriction(path, row, counts, target, modes, version) -> str | None:
    if version != "0.92.17.0":
        return "Unsupported renderer version"
    if not target:
        return "No unambiguous active display matched AutoNet Hello"
    if counts[path] != 1:
        return "Duplicate path"
    if not path.startswith((target.path + "/", *_GLOBAL)):
        return "Inactive display or protected branch"
    props = row["props"]
    if "raw_hex" in props or row["type"] == "binary":
        return "Opaque or binary data"
    if path == target.path + "/hdr/hdrNits" and (modes != ["toneMapMath"] or row["type"] != "integer"):
        return "hdrNits requires toneMapMath and an integer field"
    try:
        if _codec._scalar(row, _text(props["value"])) != (props["value"], props["text"]):
            return "Stored value and display text disagree"
    except FormatError as exc:
        return str(exc)
    return None


@dataclass(frozen=True, slots=True)
class Snapshot:
    """All fields from one read. Explicit display lookup never changes the write target."""

    revision: int
    displays: tuple[Display, ...]
    target: Display | None
    target_issue: str | None
    settings: tuple[Setting, ...] = field(repr=False)
    _raw: bytes = field(repr=False)
    _owner: object = field(repr=False)

    @classmethod
    def _parse(cls, raw: bytes, renderer: Renderer, owner: object) -> Snapshot:
        doc = _codec.parse_settings(raw)
        rows = list(_codec.walk(doc["root"]))
        displays = tuple(_display(p, r) for p, r in rows if r["type"] == "device" and "folders" in r)
        target, issue = _target(displays, renderer.monitor)
        counts = Counter(p for p, _ in rows)
        modes = [r["props"].get("value") for p, r in rows if target and p == target.path + "/hdr/hdrMode"]
        fields = []
        for path, row in rows:
            if "folders" in row:
                continue
            props = row["props"]
            locked = _restriction(path, row, counts, target, modes, renderer.version)
            if "raw_hex" in props:
                value, default = bytes.fromhex(props["raw_hex"]), None
            elif row["type"] == "binary":
                value, default = bytes.fromhex(props["value"]), bytes.fromhex(props["default"])
            else:
                value, default = props["value"], props["default"]
            fields.append(
                Setting(
                    path, row["id"], row["name"], row["type"], value, default, props.get("range", ""), locked
                )
            )
        return cls(doc["revision"], displays, target, issue, tuple(fields), raw, owner)

    def display(self, key: str) -> Display:
        """Resolve one display by exact ID or name for inspection, never for retargeting writes."""
        matches = [d for d in self.displays if key and key in (d.id, d.name)]
        if len(matches) != 1 or sum(d.path == matches[0].path for d in self.displays) != 1:
            raise IdentityError(f"Missing or ambiguous display {key!r}; check snapshot.displays")
        return matches[0]

    def find(self, query: str = "", *, display: str | None = None) -> tuple[Setting, ...]:
        """Case-insensitive substring search, optionally scoped to one display's subtree."""
        q = query.casefold()
        prefix = self.display(display).path + "/" if display is not None else ""
        return tuple(
            s
            for s in self.settings
            if s.path.startswith(prefix) and (q in s.path.casefold() or q in s.name.casefold())
        )

    def setting(self, key: str, *, display: str | None = None) -> Setting:
        """Resolve a path or field ID. An explicit display limits reads to its subtree."""
        if not isinstance(key, str) or not key:
            raise SettingError("A setting ID or full path is required")
        if display is not None:
            prefix = self.display(display).path + "/"
            hits = [s for s in self.settings if s.path.startswith(prefix) and key in (s.id, s.path)]
        elif key.startswith("/"):
            hits = [s for s in self.settings if s.path == key]
        else:
            hits = [
                s
                for s in self.settings
                if s.id == key
                and (
                    s.path.startswith(_GLOBAL) or (self.target and s.path.startswith(self.target.path + "/"))
                )
            ]
        if len(hits) != 1:
            raise SettingError(f"{key!r}: {len(hits)} matches. Use find() and an unambiguous full path.")
        return hits[0]

    def __getitem__(self, key: str) -> Value:
        return self.setting(key).value

    def preview(self, changes: Mapping[str, Scalar]) -> tuple[Change, ...]:
        """Validate a batch locally, resolve aliases and omit unchanged fields."""
        if not self.target:
            raise IdentityError(self.target_issue or "Cannot determine the active display")
        if not isinstance(changes, Mapping) or not changes:
            raise SettingError("Pass a nonempty mapping of setting IDs or paths to new values")
        resolved: dict[str, Scalar] = {}
        delta = []
        for key, new in changes.items():
            item = self.setting(key)
            if item.path in resolved:
                raise SettingError(f"Duplicate field in batch: {item.path}")
            if item.read_only_reason:
                raise SettingError(f"{key}: {item.read_only_reason}")
            old = item.value
            if isinstance(old, bytes) or type(new) is not type(old):
                raise SettingError(f"{key}: expected {item.kind}")
            try:
                _codec._scalar({"type": item.kind, "props": {"range": item.domain}}, _text(new))
            except FormatError as exc:
                raise SettingError(f"{key}: {exc}") from exc
            resolved[item.path] = new
            if old != new:
                delta.append(Change(item.path, old, new))
        hdr = self.target.path + "/hdr/"
        if hdr + "hdrNits" in resolved and resolved.get(hdr + "hdrMode", "toneMapMath") != "toneMapMath":
            raise SettingError("Cannot change hdrNits while leaving toneMapMath")
        return tuple(delta)
