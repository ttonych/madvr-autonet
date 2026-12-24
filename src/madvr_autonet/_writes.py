"""Guarded mcfg import, backups and live/persisted verification."""

from __future__ import annotations

import time
from datetime import datetime
from pathlib import Path
from tempfile import mkdtemp
from typing import TypeAlias

from . import _codec
from ._demo import Demo
from ._transport import AutoNet
from .errors import ConflictError, MadVRError, TransportError, UnconfirmedWrite
from .model import Change, Snapshot, _text

Channel: TypeAlias = AutoNet | Demo
Sources: TypeAlias = tuple[bytes | None, bytes | None]


def _persisted_body(data: bytes) -> bytes:
    doc = _codec.parse_settings(data)
    for _, row in _codec.walk(doc["root"]):
        if row["type"] == "id" and "folders" in row:
            row["props"].update(active=False, render_target=False)
    return _codec._rebuild(doc["root"])


def _same_live(sent: bytes, actual: bytes, target_path: str) -> bool:
    size = _codec.HEADER.size
    if sent[size:] == actual[size:]:
        return True
    # The import may clear the selected display's target bit, not move it.
    doc = _codec.parse_settings(sent)
    for path, row in _codec.walk(doc["root"]):
        if path == target_path and row["type"] == "device":
            for item in row["folders"]:
                if item["type"] == "id":
                    item["props"]["render_target"] = False
    return _codec._rebuild(doc["root"]) == actual[size:]


def _verify_sources(live: bytes, sources: Sources) -> None:
    revision = _codec.parse_settings(live)["revision"]
    saved = [(_codec.parse_settings(data)["revision"], data) for data in sources if data is not None]
    if not saved or max(r for r, _ in saved) != revision:
        raise ConflictError("No current persisted copy matching the renderer revision")
    # A stale file can coexist with a newer HKCU copy. Check all copies tied for newest.
    expected = _persisted_body(live)
    for r, data in saved:
        if r == revision and _persisted_body(data) != expected:
            raise ConflictError("Saved settings differ from the renderer")


def _backup(directory: Path, live: bytes, sources: Sources) -> Path:
    directory.mkdir(parents=True, exist_ok=True)
    prefix = datetime.now().strftime("%Y%m%d_%H%M%S_")
    backup = Path(mkdtemp(prefix=prefix, dir=directory))
    for label, raw in zip(("live", "disk", "hkcu"), (live, *sources)):
        if raw is not None:
            path = backup / (label + ".bin")
            with path.open("xb") as stream:
                stream.write(raw)
            if path.read_bytes() != raw:
                raise MadVRError(f"Backup verification failed: {path}")
    return backup


def prepare(
    channel: Channel, before: Snapshot, delta: tuple[Change, ...], directory: Path
) -> tuple[bytes, Path | None]:
    edits = {c.path: (_text(c.before), _text(c.after)) for c in delta}
    sent = _codec.edit_many(before._raw, edits)
    try:
        sources = channel.saved_sources()
        _verify_sources(before._raw, sources)
        backup = None if isinstance(channel, Demo) else _backup(directory, before._raw, sources)
        if channel.saved_sources() != sources or channel.read() != before._raw:
            raise ConflictError("Concurrent change before SetSettings; no write")
    except OSError as exc:
        raise MadVRError(f"Cannot check or back up settings; no write: {exc}") from exc
    return sent, backup


def send_once(channel: Channel, before: Snapshot, sent: bytes) -> bytes:
    """Do not retry SetSettings, even if only the reply was lost."""
    assert before.target is not None
    try:
        try:
            channel.write(sent)
        except TransportError:
            # A fresh connection can overtake the original callback.
            for delay in (0.25, 0.5, 1.0):
                actual = channel.read()
                if _codec.parse_settings(actual)["revision"] != before.revision:
                    break
                time.sleep(delay)
            else:
                actual = channel.read()
        else:
            actual = channel.read()
        revision = _codec.parse_settings(actual)["revision"]
        if revision != before.revision + 1 or not _same_live(sent, actual, before.target.path):
            raise UnconfirmedWrite("Unexpected revision or live data after SetSettings; read before retrying")
    except UnconfirmedWrite:
        raise
    except (MadVRError, OSError) as exc:
        raise UnconfirmedWrite(f"Cannot confirm live change; do not resend: {exc}") from exc
    try:
        _verify_sources(actual, channel.saved_sources())
    except (MadVRError, OSError) as exc:
        raise UnconfirmedWrite(
            f"Live change confirmed but persistence not verified; do not resend: {exc}"
        ) from exc
    return actual
