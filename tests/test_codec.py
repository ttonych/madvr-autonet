"""Small mcfg records built independently of the parser. No installed madVR needed."""

import struct
import unittest

from madvr_autonet import _codec as m


def i32(n):
    return struct.pack("<i", n)


def block(data):
    return i32(len(data)) + data


def wide(text):
    return block(text.encode("utf-16-le"))


def leaf(kind, key, display, payload, version=1):
    props = wide(display) + i32(version) + payload
    return block(kind) + block(key) + block(b"label\xb0") + wide("help") + block(b"") + block(props)


def node(kind=b"folder", key=b"root", props=b"", folders=(), values=()):
    return (
        block(kind)
        + block(key)
        + wide("D\u00e9mo \u0410")
        + block(b"Tab")
        + i32(2)
        + i32(1)
        + wide("help")
        + block(b"")
        + block(props)
        + i32(len(folders))
        + i32(len(values))
        + b"".join(block(c) for c in (*folders, *values))
    )


HEADER = b"mcfg\x01\0\0\0" + struct.pack("<q", 2**34 + 7)


class SettingsTests(unittest.TestCase):
    def test_reversible_typed_edits(self):
        raw = HEADER + node(
            values=[
                leaf(b"integer", b"gain", "-3", i32(-3) + block(b"-9..9") + i32(-1) + i32(0)),
                leaf(b"integer", b"size", "8", i32(8) + block(b"3|4|8") + i32(-1) + i32(3)),
                leaf(b"string", b"mode", "a", wide("a") + wide("a|test") + wide("") * 2),
                leaf(b"boolean", b"flag", "+", b"\x01" + i32(-1) + b"\x00"),
                leaf(b"string", b"file", "x", wide("x") + wide("") * 3),
                leaf(b"binary", b"lut", "", block(b"abc") + block(b"") * 2),
            ]
        )
        for key, old, new, target in (
            ("gain", "-3", "9", 9),
            ("size", "8", "4", 4),
            ("mode", "a", "test", "test"),
            ("flag", "true", "false", False),
        ):
            path = "/root/" + key
            sent = m.edit_many(raw, {path: (old, new)})
            self.assertEqual(m.setting(m.parse_settings(sent), path)["props"]["value"], target)
            self.assertEqual(m.edit_many(sent, {path: (new, old)}), raw)
        for key, old, new in (
            ("gain", "-3", "-10"),
            ("size", "8", "6"),
            ("mode", "a", "TEST"),
            ("flag", "true", "1"),
            ("file", "x", "y"),
            ("lut", "abc", "xyz"),
        ):
            self.assertRaises(m.FormatError, m.edit_many, raw, {"/root/" + key: (old, new)})

    def test_tree_and_scalar_layouts(self):
        display = struct.pack("<4i", 1920, 1080, 60, 1)
        values = [
            leaf(b"integer", b"gain", "-3", i32(-3) + block(b"-9..9") + i32(-1) + i32(0)),
            leaf(b"string", b"key", "Ctrl+J", wide("Ctrl+J") + wide("") * 3),
            leaf(b"boolean", b"flag", "+", b"\x01" + i32(-1) + b"\x00"),
            leaf(b"binary", b"displayModesData", "", block(display) + block(b"") + block(b"-")),
        ]
        identity = node(b"id", b"testID", i32(2) + block(b"edid") + b"\x01\x00")
        device = node(b"device", b"test", i32(1) + block(b"beamer"), [identity], values)
        raw = HEADER + node(folders=[device])
        doc = m.parse_settings(raw)
        self.assertEqual(doc["revision"], 2**34 + 7)
        self.assertEqual(HEADER + m._rebuild(doc["root"]), raw)
        items = dict(m.walk(doc["root"]))
        self.assertEqual(items["/root/test/gain"]["props"]["value"], -3)
        self.assertEqual(items["/root/test/gain"]["props"]["default"], 0)
        self.assertEqual(items["/root/test/flag"]["props"]["neutral"], -1)
        self.assertIs(items["/root/test/testID"]["props"]["active"], True)
        self.assertIs(items["/root/test/testID"]["props"]["render_target"], False)
        self.assertEqual(items["/root/test/key"]["props"]["value"], "Ctrl+J")
        for item in items.values():
            start, size = item["offset"], item["size"]
            self.assertEqual(m._rebuild(item), raw[start : start + size])

    def test_bad_lengths_header_version_and_trailing_bytes(self):
        raw = HEADER + node(values=[leaf(b"boolean", b"flag", "-", bytes(6))])
        for bad in (
            raw[:5],
            b"abcd" + raw[4:],
            raw[:4] + i32(2) + raw[8:],
            HEADER + i32(-1),
            HEADER + i32(2**30),
            raw[:-1],
            raw + b"\0",
            raw[:-1] + b"\x02",
            HEADER + node(values=[leaf(b"string", b"x", "", b"", 3)]),
            HEADER + node()[:-4] + i32(-2),
            HEADER + node()[:-4] + i32(1) + i32(99999),
            HEADER + node(folders=[node() + b"extra"]),
        ):
            with self.subTest(tail=bad[-10:]), self.assertRaises(m.FormatError):
                m.parse_settings(bad)

    def test_profile_id_v1_and_unknown_data(self):
        legacy_id = node(b"id", b"legacy", i32(1) + block(b"id") + b"\x00")
        extra = leaf(b"new", b"opaque", "test", b"\xff\x00")
        profile = node(b"profile", b"HD", i32(1), [legacy_id], [extra])
        group = node(b"profileRoot", b"group", i32(1), [profile])
        doc = m.parse_settings(HEADER + node(folders=[group]))
        records = dict(m.walk(doc["root"]))
        self.assertNotIn("render_target", records["/root/group/HD/legacy"]["props"])
        self.assertTrue(records["/root/group/HD/opaque"]["props"]["raw_hex"].endswith("ff00"))
