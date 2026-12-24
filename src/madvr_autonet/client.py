"""Public synchronous AutoNet client. The renderer is never written implicitly on close."""

from __future__ import annotations

import os
from collections.abc import Iterator, Mapping
from contextlib import contextmanager
from pathlib import Path
from threading import RLock
from types import TracebackType
from typing import Self

from . import _transport, _writes
from ._demo import Demo
from .errors import ConflictError, IdentityError, MadVRError, ReadOnlyError, RestoreError, TransportError
from .model import Change, Renderer, Scalar, Snapshot


class Client:
    """One local renderer session. Construct via connect() or demo()."""

    def __init__(self, channel: _writes.Channel, *, write: bool, backup_dir: Path):
        self._channel = channel
        self._write = write is True
        self._backup_dir = backup_dir
        self._last_backup: Path | None = None
        self._owner = object()
        self._lock = RLock()
        self._closed = self._in_trial = self._needs_read = False
        self._undo: tuple[str, tuple[Change, ...]] | None = None
        hello = channel.hello
        simulated = isinstance(channel, Demo)
        self._renderer = Renderer(
            "Demo" if simulated else _transport.player_name(channel.pid),
            channel.pid,
            channel.instance,
            hello.get("monitorName", ""),
            hello.get("gpuName", ""),
            hello.get("mvrVersion", ""),
            simulated,
        )

    @property
    def renderer(self) -> Renderer:
        return self._renderer

    @property
    def read_only(self) -> bool:
        return not self._write

    @property
    def undo_changes(self) -> tuple[Change, ...]:
        """The last reversible batch, in its original direction, for a confirmation dialog."""
        return self._undo[1] if self._undo else ()

    @property
    def last_backup(self) -> Path | None:
        """Directory of the last verified pre-write backup, never set in demo mode."""
        return self._last_backup

    def __enter__(self) -> Self:
        self._ensure_open()
        return self

    def __exit__(
        self, exc_type: type[BaseException] | None, exc: BaseException | None, traceback: TracebackType | None
    ) -> None:
        self.close()

    def close(self) -> None:
        """Release the worker. Does not undo permanent edits."""
        with self._lock:
            if self._in_trial:
                raise ConflictError("Finish the temporary block before closing")
            if not self._closed:
                self._channel.close()
                self._closed = True

    def _ensure_open(self) -> None:
        if self._closed:
            raise MadVRError("Client is closed")

    def _ensure_writable(self) -> None:
        self._ensure_open()
        if self.read_only:
            raise ReadOnlyError("Connection is read-only; explicitly opt in with write=True")
        if self._needs_read:
            raise ConflictError("Previous write not verified; read and inspect settings first")
        if self._in_trial:
            raise ConflictError("Finish the current temporary block before another write")

    def read(self) -> Snapshot:
        """Fetch a fresh, immutable snapshot from the connected renderer."""
        with self._lock:
            self._ensure_open()
            result = Snapshot._parse(self._channel.read(), self.renderer, self._owner)
            self._needs_read = False
            return result

    def _plan(self, changes: Mapping[str, Scalar], snapshot: Snapshot) -> tuple[Snapshot, tuple[Change, ...]]:
        self._ensure_writable()
        if snapshot._owner is not self._owner:
            raise IdentityError("Snapshot belongs to a different client")
        current = self.read()
        if current._raw != snapshot._raw:
            raise ConflictError("Settings have changed since read(); refresh the editor")
        return current, current.preview(changes)

    def _commit(self, before: Snapshot, delta: tuple[Change, ...]) -> Snapshot:
        if not delta:
            return before
        sent, self._last_backup = _writes.prepare(self._channel, before, delta, self._backup_dir)
        self._needs_read = True
        try:
            raw = _writes.send_once(self._channel, before, sent)
            result = Snapshot._parse(raw, self.renderer, self._owner)
        except BaseException:
            self._undo = None
            raise
        self._needs_read = False
        return result

    def apply(self, changes: Mapping[str, Scalar], *, snapshot: Snapshot) -> Snapshot:
        """Keep a validated batch in one SetSettings and return its verified readback."""
        with self._lock:
            before, delta = self._plan(changes, snapshot)
            after = self._commit(before, delta)
            if delta and before.target:
                self._undo = before.target.path, delta
            return after

    def _restore(self, target: str, delta: tuple[Change, ...]) -> Snapshot:
        current = self.read()
        if not current.target or current.target.path != target:
            raise IdentityError("Active display changed; not restoring")
        inverse = {}
        for change in delta:
            value = current[change.path]
            if type(value) is not type(change.before) or value not in (change.before, change.after):
                raise ConflictError(f"Another edit at {change.path}; not restoring")
            if value != change.before:
                inverse[change.path] = change.before
        if not inverse:
            return current
        return self._commit(current, current.preview(inverse))

    def undo(self) -> Snapshot:
        """Restore just the last apply() in this session, preserving unrelated edits."""
        with self._lock:
            self._ensure_writable()
            if not self._undo:
                raise ConflictError("Nothing to undo in this session")
            after = self._restore(*self._undo)
            self._undo = None
            return after

    @contextmanager
    def temporary(self, changes: Mapping[str, Scalar], *, snapshot: Snapshot) -> Iterator[Snapshot]:
        """Apply on entry and attempt a verified field-level restore on exit."""
        with self._lock:
            before, delta = self._plan(changes, snapshot)
            after = self._commit(before, delta)
            self._in_trial = True
        try:
            yield after
        finally:
            with self._lock:
                try:
                    if delta and before.target:
                        self._restore(before.target.path, delta)
                except (MadVRError, OSError) as exc:
                    raise RestoreError(
                        f"Temporary settings not restored; inspect the renderer: {exc}"
                    ) from exc
                finally:
                    self._in_trial = False


def connect(
    *, folder: str | Path | None = None, write: bool = False, backup_dir: str | Path | None = None
) -> Client:
    """Connect to a running local madVR Build 210 x64 instance. Read-only by default."""
    if type(write) is not bool:
        raise TypeError("write must be a bool")
    directory = (
        Path(backup_dir)
        if backup_dir is not None
        else Path(os.environ.get("LOCALAPPDATA", Path.home())) / "madVR-AutoNet-Backups"
    )
    folder = Path(folder) if folder is not None else _transport.installation()
    try:
        channel = _transport.AutoNet(folder)
    except (OSError, RuntimeError) as exc:
        raise TransportError(f"Cannot start AutoNet worker: {exc}") from exc
    try:
        return Client(channel, write=write, backup_dir=directory.resolve())
    except BaseException:
        channel.close()
        raise


def demo(*, write: bool = True) -> Client:
    """Create an isolated, writable in-memory renderer. No native calls or filesystem writes."""
    return Client(Demo(), write=write, backup_dir=Path())
