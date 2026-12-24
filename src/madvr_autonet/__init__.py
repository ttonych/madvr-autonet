"""Unofficial Python interface to local madVR settings via AutoNet."""

from .client import Client, connect, demo
from .errors import (
    ConflictError,
    FormatError,
    IdentityError,
    MadVRError,
    ReadOnlyError,
    RestoreError,
    SettingError,
    TransportError,
    UnconfirmedWrite,
)
from .model import Change, Display, Renderer, Scalar, Setting, Snapshot, Value

__all__ = [
    "Change",
    "Client",
    "ConflictError",
    "Display",
    "FormatError",
    "IdentityError",
    "MadVRError",
    "ReadOnlyError",
    "Renderer",
    "RestoreError",
    "Scalar",
    "Setting",
    "SettingError",
    "Snapshot",
    "TransportError",
    "UnconfirmedWrite",
    "Value",
    "connect",
    "demo",
]
