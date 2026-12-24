"""Exceptions shared by the SDK and the local worker."""


class MadVRError(Exception):
    """Base class for madVR errors."""


class TransportError(MadVRError):
    """The local renderer did not respond, or the native worker failed."""


class IdentityError(MadVRError):
    """The renderer identity changed, or the active display is ambiguous."""


class FormatError(MadVRError, ValueError):
    """Unsupported mcfg bytes, version, or inconsistent field encoding."""


class SettingError(MadVRError, ValueError):
    """Setting not found, ambiguous, protected, or invalid for this display."""


class ReadOnlyError(MadVRError):
    """This connection does not permit writes."""


class ConflictError(MadVRError):
    """The expected snapshot, target or persisted settings no longer match."""


class UnconfirmedWrite(MadVRError):
    """A write was attempted but not verified. Never replay automatically."""


class RestoreError(MadVRError):
    """A temporary change could not be safely undone."""
