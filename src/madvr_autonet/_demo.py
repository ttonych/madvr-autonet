"""An isolated in-memory renderer for examples and application tests."""

from __future__ import annotations

from dataclasses import dataclass

from . import _codec as fmt


@dataclass(frozen=True)
class Control:
    group: str
    key: str
    value: object
    domain: str = ""


CONTROLS = (
    Control("hdr", "hdrNits", 120, "20..10000"),
    Control("hdr", "hdrShadowRecovery", 1, "0..6"),
    Control("hdr", "hdrContrastRecovery", 6, "0..16"),
    Control("hdr", "hdrHueShift", 1, "0..2"),
    Control("hdr", "dynamicTuning", 50, "0..500"),
    Control("hdr", "bakedInDesat", 5, "0..200"),
    Control("basicRendering", "autoQueueSize", True),
    Control("basicRendering", "cpuQueueSize", 16, "4..128"),
    Control("basicRendering", "gpuQueueSize", 8, "4..24"),
    Control("dithering", "ditheringAlgo", "ordered", "random|ordered|errorDifLowNoise|errorDifMedNoise"),
)


def simulation():
    """Build synthetic records, never derive distributable fixtures from live data."""

    def leaf(control):
        value = control.value
        kind = {bool: "boolean", int: "integer", str: "string"}[type(value)]
        text = ("+" if value else "-") if kind == "boolean" else str(value)
        props = dict(
            text=text,
            value=value,
            version=1,
            range=control.domain,
            neutral="" if kind == "string" else 0,
            default=value,
        )
        return dict(type=kind, id=control.key, props=props, name=control.key, help="", reserved="")

    def node(key, children=(), values=(), kind="folder", **props):
        return dict(
            type=kind,
            id=key,
            name="Studio Display" if kind == "device" else key,
            tab="",
            tab_version=1,
            tab_compatible=1,
            help="",
            reserved="",
            folders=list(children),
            values=list(values),
            props=props or {"raw_hex": ""},
        )

    def page(group):
        return node(group, values=[leaf(c) for c in CONTROLS if c.group == group])

    hdr = page("hdr")
    hdr["values"].append(leaf(Control("hdr", "hdrMode", "toneMapMath", "auto|toneMapMath")))
    identity = node("identity", kind="id", id_type="edid", version=2, active=True, render_target=True)
    device = node("SIMULATED", [identity, hdr], kind="device", device_type="monitor", version=1)
    root = node(
        "root", [node("devices", [device]), node("rendering", [page("basicRendering"), page("dithering")])]
    )
    return fmt.HEADER.pack(b"mcfg", 1, 1) + fmt._rebuild(root)


class Demo:
    hello = {"mvrVersion": "0.92.17.0", "monitorName": "Studio Display", "gpuName": "Simulator"}
    pid = 0
    instance = 0

    def __init__(self):
        self.raw = simulation()

    def read(self) -> bytes:
        return self.raw

    def write(self, data: bytes) -> None:
        revision = fmt.parse_settings(self.raw)["revision"]
        self.raw = fmt.HEADER.pack(b"mcfg", 1, revision + 1) + data[fmt.HEADER.size :]

    def saved_sources(self) -> tuple[None, bytes]:
        return None, self.raw

    def close(self) -> None:
        pass
