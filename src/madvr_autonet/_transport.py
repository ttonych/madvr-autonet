"""Local AutoNet: a spawned process owns each DLL connection and its socket cache."""

from __future__ import annotations

import ctypes as ct
import hashlib
import logging
import multiprocessing as mp
import os
import socket
import sys
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from multiprocessing.process import BaseProcess

    if sys.platform == "win32":
        from multiprocessing.connection import PipeConnection as WorkerPipe
    else:
        from multiprocessing.connection import Connection as WorkerPipe

from .errors import IdentityError, TransportError


AX_SHA256 = "c4093c6dfc2f549fab5f08bc940587c6fcb35195f8a589b1130d58bf5e4460e4"
RENDERER_KEY = r"CLSID\{E1A8B82A-32CE-4B0D-BE0D-AA68C772E423}\InprocServer32"
DLL_SHA256 = "42079208e8bb36467ceff4dd99c9ad3a3905ff7bf047e6b9dc3586e06937a47a"
COMPONENT = b"madVR"
TIMEOUT_MS = 3000
CONNECT_MS = 1000
REGISTRY_KEY = r"Software\madshi\madVR"
_LOG = logging.getLogger(__name__)


def installation() -> Path:
    if sys.platform == "win32":
        import winreg

        try:
            with winreg.OpenKey(winreg.HKEY_CLASSES_ROOT, RENDERER_KEY) as key:
                path = winreg.QueryValueEx(key, "")[0]
                return Path(os.path.expandvars(path.strip('"'))).parent
        except OSError:
            pass
    return Path(os.environ.get("ProgramFiles", r"C:\Program Files")) / "madVR"


def verify_installation(folder: Path) -> None:
    if sys.platform != "win32" or ct.sizeof(ct.c_void_p) != 8:
        raise TransportError("Use 64-bit Python on Windows for live AutoNet")
    try:
        for name, digest in (("madVR64.ax", AX_SHA256), ("madHcNet64.dll", DLL_SHA256)):
            if hashlib.sha256((folder / name).read_bytes()).hexdigest() != digest:
                raise TransportError(f"Unsupported madVR Build 210 file: {folder / name}")
    except OSError as exc:
        raise TransportError(f"Cannot read madVR installation: {exc}") from exc


def player_name(pid: int) -> str:
    if sys.platform == "win32" and pid:
        from ctypes import wintypes as wt

        kernel = ct.WinDLL("kernel32")
        kernel.OpenProcess.argtypes = [wt.DWORD, wt.BOOL, wt.DWORD]
        kernel.OpenProcess.restype = wt.HANDLE
        kernel.QueryFullProcessImageNameW.argtypes = [wt.HANDLE, wt.DWORD, wt.LPWSTR, ct.POINTER(wt.DWORD)]
        kernel.CloseHandle.argtypes = [wt.HANDLE]
        handle = kernel.OpenProcess(0x1000, False, pid)  # QUERY_LIMITED_INFORMATION
        if handle:
            try:
                buf = ct.create_unicode_buffer(32768)
                size = wt.DWORD(len(buf))
                if kernel.QueryFullProcessImageNameW(handle, 0, buf, ct.byref(size)):
                    return Path(buf.value).name
            finally:
                kernel.CloseHandle(handle)
    return "PID " + str(pid)


def _load_dll(name: str):
    if sys.platform != "win32":
        raise TransportError("The live worker requires Windows")
    return ct.WinDLL(name)


class _Native:
    """One DLL session per worker. No LAN discovery or listener."""

    def __init__(self, dll_path):
        if hashlib.sha256(dll_path.read_bytes()).hexdigest() != DLL_SHA256:
            raise TransportError(f"Unverified AutoNet ABI: {dll_path}")
        # The direct DLL export expects Winsock to be initialized by the caller.
        socket.gethostname()
        self.dll = _load_dll(str(dll_path))
        u32, u64, ptr, text = ct.c_uint32, ct.c_uint64, ct.c_void_p, ct.c_char_p
        out, size = ct.POINTER(ptr), ct.POINTER(u32)
        self.connect = self.dll.AutoNet_Connect
        self.connect.argtypes = [text, text, ct.POINTER(u64), u32]
        self.connect.restype = u64
        self.get_hello = self.dll.AutoNet_GetHello
        self.get_hello.argtypes = [u64, text, ct.POINTER(u64), out, size, size]
        self.get_hello.restype = ct.c_int32
        self.send = self.dll.AutoNet_Send
        self.send.argtypes = [u64, text, u64, text, ptr, u32, out, size, u32]
        self.send.restype = ct.c_int32
        self.free = _load_dll("kernel32").LocalFree
        self.free.argtypes = [ptr]
        self.free.restype = ptr
        instance = u64()
        self.handle = self.connect(b"127.0.0.1", COMPONENT, ct.byref(instance), CONNECT_MS)
        self.instance = instance.value
        if not self.handle or not self.instance:
            raise TransportError("No local madVR renderer on AutoNet. Start playback with madVR.")
        buf, length, pid = ptr(), u32(), u32()
        ok = self.get_hello(
            self.handle, COMPONENT, ct.byref(instance), ct.byref(buf), ct.byref(length), ct.byref(pid)
        )
        hello = self._take(buf, length).decode("utf-16-le").rstrip("\0")
        if not ok or instance.value != self.instance:
            raise TransportError("Lost madVR instance during handshake")
        self.pid = pid.value
        self.hello = dict(pair.split("=", 1) for pair in hello.split("\t") if "=" in pair)

    def _take(self, buf, length) -> bytes:
        try:
            if length.value > 16 * 1024 * 1024 or (length.value and not buf.value):
                raise TransportError("Invalid AutoNet reply size")
            return ct.string_at(buf, length.value) if length.value else b""
        finally:
            if buf.value:
                self.free(buf)

    def request(self, command: bytes, data: bytes, timeout_ms: int):
        buf, length = ct.c_void_p(), ct.c_uint32()
        rc = self.send(
            self.handle,
            COMPONENT,
            self.instance,
            command,
            data,
            len(data),
            ct.byref(buf),
            ct.byref(length),
            timeout_ms,
        )
        return rc, self._take(buf, length)


def _worker(pipe, dll_path):
    # DLL state and its socket cache are process-global. A new process gives
    # us a fresh connection even when the old native call never returns.
    with pipe:
        try:
            client = _Native(dll_path)
            pipe.send((True, (client.pid, client.instance, client.hello)))
            while True:
                command, data, timeout_ms = pipe.recv()
                pipe.send((True, client.request(command, data, timeout_ms)))
        except (EOFError, BrokenPipeError):
            return
        except Exception as exc:
            pipe.send((False, str(exc)))


class AutoNet:
    """Single-threaded controller. Retry a read once, never replay a write."""

    def __init__(self, folder: Path):
        self.folder = folder.resolve()
        verify_installation(self.folder)
        self._process: BaseProcess | None = None
        self._pipe: WorkerPipe | None = None
        self._identity: tuple | None = None
        self._connect()

    def close(self) -> None:
        if self._pipe is not None:
            self._pipe.close()
            self._pipe = None
        if self._process is not None:
            proc, self._process = self._process, None
            proc.join(0.25)
            if proc.is_alive():
                proc.terminate()
                proc.join(0.5)
            if not proc.is_alive():
                proc.close()

    def _receive(self, label: str, seconds: float):
        if self._pipe is None:
            raise TransportError(f"{label}: no worker pipe")
        try:
            if not self._pipe.poll(seconds):
                raise TransportError(f"{label}: native worker deadline ({seconds:g}s)")
            ok, value = self._pipe.recv()
        except (EOFError, OSError) as exc:
            raise TransportError(f"{label}: worker disconnected") from exc
        if not ok:
            raise TransportError(f"{label}: {value}")
        return value

    def _connect(self) -> None:
        ctx = mp.get_context("spawn")
        self._pipe, child = ctx.Pipe()
        dll = self.folder / "madHcNet64.dll"
        proc = ctx.Process(target=_worker, args=(child, dll), daemon=True)
        try:
            with child:
                proc.start()
                self._process = proc
            pid, instance, hello = self._receive("Connect", CONNECT_MS / 1000 + 3)
            identity = pid, instance, hello.get("monitorName"), hello.get("mvrVersion")
            if self._identity is not None and identity != self._identity:
                raise IdentityError("Renderer PID, instance, monitor or version changed; stopping")
            self._identity = identity
            self.pid, self.instance, self.hello = pid, instance, hello
        except BaseException:
            self.close()
            raise

    def _request(self, command: bytes, data: bytes = b"") -> bytes:
        if self._pipe is None:
            self._connect()
        if self._pipe is None:
            raise TransportError("No worker pipe after connection")
        label = command.decode("ascii")
        limit = TIMEOUT_MS
        try:
            self._pipe.send((command, data, limit))
            rc, reply = self._receive(label, limit / 1000 + 1)
            info = f"{label} rc={rc} bytes={len(reply)}"
            _LOG.debug(info)
            if reply == b"?":
                raise TransportError(f"reply timeout: {info}")
            if command == b"GetSettings" and (not rc or not reply.startswith(b"mcfg")):
                raise TransportError(f"no settings snapshot: {info}")
            # '-' also means that the callback had no payload. Only the
            # subsequent GetSettings can establish whether a write committed.
            return reply
        except (EOFError, OSError) as exc:
            self.close()
            raise TransportError(f"{label}: lost worker pipe") from exc
        except BaseException:
            self.close()
            raise

    def read(self) -> bytes:
        try:
            return self._request(b"GetSettings")
        except TransportError as exc:
            _LOG.debug("Retrying a read on a fresh worker: %s", exc)
            return self._request(b"GetSettings")

    def write(self, data: bytes) -> None:
        self._request(b"SetSettings", data)

    def saved_sources(self) -> tuple[bytes | None, bytes | None]:
        if sys.platform != "win32":
            raise TransportError("The live worker requires Windows")
        import winreg

        try:
            disk = (self.folder / "settings.bin").read_bytes()
        except FileNotFoundError:
            disk = None
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, REGISTRY_KEY) as key:
                reg, kind = winreg.QueryValueEx(key, "Settings")
            if kind != winreg.REG_BINARY:
                raise TransportError("Unexpected registry Settings type")
        except FileNotFoundError:
            reg = None
        return disk, reg
