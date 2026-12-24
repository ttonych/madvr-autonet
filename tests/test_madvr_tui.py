"""Keyboard, navigation, and the write boundary. No DLL calls."""

import asyncio
import contextlib
import io
import sys
from types import SimpleNamespace
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import madvr_tui as t

try:
    from prompt_toolkit.data_structures import Size
    from prompt_toolkit.input import create_pipe_input
    from prompt_toolkit.output import DummyOutput
except ModuleNotFoundError:
    create_pipe_input = None


NITS = "/root/devices/SIMULATED/hdr/hdrNits"
AUTO = "/root/rendering/basicRendering/autoQueueSize"
ALGO = "/root/rendering/dithering/ditheringAlgo"


class InspectionTests(unittest.TestCase):
    def test_demo_opt_in_and_guide(self):
        with (
            patch.object(sys, "argv", ["madvr-tui", "--demo", "--inspect", "hdrNits"]),
            contextlib.redirect_stdout(io.StringIO()) as out,
        ):
            t.main()
        report = json.loads(out.getvalue())
        self.assertEqual(report["mode"], "demo")
        self.assertIs(report["read_only"], True)
        self.assertEqual(report["matches"][0]["value"], 120)
        self.assertIn("нитах", report["matches"][0]["description"])
        self.assertNotIn("SIMULATED", out.getvalue())

    def test_live_inspection_cannot_write(self):
        with (
            patch.object(t.net, "connect", return_value=t.net.demo(write=False)) as connect,
            patch.object(sys, "argv", ["madvr-tui", "--inspect"]),
            contextlib.redirect_stdout(io.StringIO()) as out,
        ):
            t.main()
        connect.assert_called_once_with(folder=None, write=False)
        self.assertNotIn("matches", json.loads(out.getvalue()))

    def test_do_not_export_binary_or_unbounded_strings(self):
        with t.net.demo() as client, contextlib.redirect_stdout(io.StringIO()) as out:
            snapshot = client.read()
            private = t.net.Setting(
                "/root/config/file", "file", "File", "string", "PRIVATE", "PRIVATE", "", None
            )
            binary = t.net.Setting("/root/config/blob", "blob", "Data", "binary", b"PRIVATE", b"", "", None)
            fake = SimpleNamespace(
                target=snapshot.target,
                revision=1,
                displays=snapshot.displays,
                settings=(private, binary),
                target_issue=None,
                find=lambda q: (private, binary),
            )
            with patch.object(client, "read", return_value=fake):
                t.inspect_settings(client, "config")
        self.assertNotIn("PRIVATE", out.getvalue())
        self.assertTrue(all("omitted" in field for field in json.loads(out.getvalue())["matches"]))


@unittest.skipIf(create_pipe_input is None, "Install the tui extra for keyboard tests")
class TuiTests(unittest.TestCase):
    def setUp(self):
        self.pipe = self.enterContext(create_pipe_input())
        self.api = self.enterContext(t.net.demo())
        self.client = self.api._channel
        self.start = self.client.read()
        self.client.write = Mock(wraps=self.client.write)
        self.s = t.BrowserSession(self.api)
        self.b = t.Browser(self.s, input=self.pipe, output=DummyOutput())

    def keys(self, *keys):
        for key in keys:
            self.b.key(key)

    def screen(self):
        return "".join(text for style, text in self.b.paint())

    def test_search_by_description(self):
        self.keys("/", *"нитах")
        self.assertEqual(self.b.selected, NITS)

    def test_target_mismatch_hdr_shortcut_is_read_only(self):
        from dataclasses import replace

        self.s.accept(replace(self.s.snapshot, target=None, target_issue="Conflicting flags"))
        self.keys("h", "enter")
        self.assertEqual(self.b.selected, NITS)
        self.assertEqual(self.b.mode, "browse")
        self.assertFalse(self.s.values)
        self.assertIn("RO", self.screen())
        self.client.write.assert_not_called()

    def test_navigation_search_and_draft(self):
        self.keys("h")
        self.assertEqual(self.b.selected, NITS)
        self.keys("enter", "9", "0", "enter", "/", *"autoQueue", "enter", "enter", "right", "enter")
        self.assertEqual(self.b.draft, {NITS: 90, AUTO: False})
        self.keys("d")
        self.assertEqual(self.b.mode, "draft")
        self.keys("a")
        self.assertIn("90", self.screen())
        self.keys("escape", "x", "y")
        self.assertFalse(self.b.draft)
        self.client.write.assert_not_called()

    def test_invalid_edit_cancel_empty_search_and_choices(self):
        self.keys("h", "enter", "1", "enter")
        self.assertTrue(self.b.error)
        self.keys("escape", "/", *"zzz")
        self.assertIn("Нет совпадений", self.screen())
        self.keys("escape", "/", *"ditheringAlgo", "enter", "enter", "right", "enter")
        self.assertEqual(self.b.draft, {ALGO: "errorDifLowNoise"})
        self.keys("delete")
        self.assertFalse(self.b.draft)

    def test_json_export(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(Path, "cwd", return_value=Path(folder)):
            self.keys("h", "enter", "8", "0", "enter", "e")
            value = json.loads(next(Path(folder).glob("*.json")).read_text(encoding="utf-8"))
        self.assertEqual((value["value"], value["draft"]), (120, 80))
        self.client.write.assert_not_called()

    def test_readonly(self):
        s = t.BrowserSession(self.enterContext(t.net.demo(write=False)))
        self.assertFalse(s.values)
        self.assertRaises(ValueError, s.stage, {}, NITS, "55")
        self.assertRaises(t.net.ReadOnlyError, s.client.apply, {NITS: 55}, snapshot=s.snapshot)
        self.client.write.assert_not_called()

    def test_small_screen_never_confirms_hidden_writes(self):
        with patch.object(self.b.app.output, "get_size", return_value=Size(rows=16, columns=70)) as size:
            self.b.desc["hdrNits"] = "Длинное описание. " * 30
            self.keys("h", "enter", "9", "1")
            self.assertIn("Новое: 91", self.screen())
            self.keys("enter", "a")
            size.return_value = Size(rows=15, columns=68)
            self.keys("y")
            self.assertEqual(self.b.confirm, "apply")
            self.keys("q")
            self.assertIn("Выйти", self.screen())
            with patch.object(self.b.app, "exit") as exit_app:
                self.keys("y")
                exit_app.assert_called_once()
        self.client.write.assert_not_called()

    def test_reject_nits_and_mode_conflict(self):
        with self.assertRaisesRegex(t.net.SettingError, "toneMapMath"):
            self.api.apply({NITS: 70, NITS.replace("hdrNits", "hdrMode"): "auto"}, snapshot=self.s.snapshot)
        self.client.write.assert_not_called()

    def test_stale_data_blocks_write(self):
        self.keys("h", "enter", "8", "5", "enter")
        self.client.raw = t.fmt.edit_many(self.start, {AUTO: ("true", "false")})
        asyncio.run(self.b.perform("apply"))
        self.assertTrue(self.b.blocked)
        self.keys("a")
        self.assertIsNone(self.b.confirm)
        self.client.write.assert_not_called()

    def test_batch_undo_and_hold(self):
        self.b.draft = {NITS: 150, AUTO: False, ALGO: "random"}
        asyncio.run(self.b.perform("apply"))
        self.assertEqual(self.client.write.call_count, 1)
        self.assertEqual(self.s.values[NITS], 150)
        asyncio.run(self.b.perform("undo"))
        self.assertEqual(self.client.raw[t.fmt.HEADER.size :], self.start[t.fmt.HEADER.size :])
        self.b.draft = {NITS: 95}
        self.b.cancel.set()
        asyncio.run(self.b.perform("test"))
        self.assertEqual(self.client.write.call_count, 4)
        self.assertEqual(self.client.raw[t.fmt.HEADER.size :], self.start[t.fmt.HEADER.size :])

    def test_real_key_bindings(self):
        async def exercise():
            async def wait_until(condition):
                while not condition():
                    await asyncio.sleep(0.02)

            async def type_keys():
                await wait_until(lambda: self.b.app.is_running)
                self.pipe.send_text("h\r95\ray")
                await wait_until(lambda: self.s.snapshot.revision == 2 and not self.b.busy)
                self.pipe.send_text("uy")
                await wait_until(lambda: self.s.snapshot.revision == 3 and not self.b.busy)
                self.pipe.send_text("q")

            await asyncio.wait_for(asyncio.gather(self.b.app.run_async(), type_keys()), 5)

        asyncio.run(exercise())
        self.assertEqual(self.client.write.call_count, 2)
        self.assertEqual(self.client.raw[t.fmt.HEADER.size :], self.start[t.fmt.HEADER.size :])


if __name__ == "__main__":
    unittest.main()
