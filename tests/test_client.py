"""SDK tests. All mutations are against locally generated, in-memory data."""

import contextlib
import copy
import io
import unittest
from dataclasses import FrozenInstanceError
from pathlib import Path
from unittest.mock import Mock, patch

import madvr_autonet as api
from madvr_autonet import _codec, _demo

NITS = "/root/devices/SIMULATED/hdr/hdrNits"
FLAG = "/root/rendering/basicRendering/autoQueueSize"
PRESET = {"hdrNits": 75, "autoQueueSize": False, "ditheringAlgo": "errorDifLowNoise"}


def replace_tree(renderer, edit):
    doc = _codec.parse_settings(renderer.raw)
    edit(doc["root"])
    renderer.raw = renderer.raw[: _codec.HEADER.size] + _codec._rebuild(doc["root"])


class ApiTests(unittest.TestCase):
    def setUp(self):
        self.client = self.enterContext(api.demo())
        self.store = self.client._channel
        self.store.write = Mock(wraps=self.store.write)
        self.start = self.client.read()

    def test_read_snapshot_lookup_and_metadata(self):
        s = self.start
        self.assertTrue(self.client.renderer.simulated)
        self.assertEqual(s.target, s.displays[0])
        self.assertEqual(s.target.name, self.client.renderer.monitor)
        self.assertEqual(s[NITS], s["hdrNits"])
        self.assertEqual(s["hdrNits"], 120)
        self.assertIs(s["autoQueueSize"], True)
        self.assertEqual(s.setting("hdrNits").bounds, (20, 10000))
        self.assertEqual(s.setting(FLAG).choices, (False, True))
        self.assertEqual(s.setting("ditheringAlgo").choices[:2], ("random", "ordered"))
        self.assertEqual(s.find("NITS"), (s.setting(NITS),))
        self.assertEqual(s.find(), s.settings)
        self.assertEqual(s.find("nonexistent"), ())
        with self.assertRaises(FrozenInstanceError):
            s.setting(NITS).value = 50
        self.assertRaises(api.SettingError, s.setting, "hdrnits")
        self.assertRaises(api.SettingError, s.setting, "/root/devices/UNKNOWN/hdr/hdrNits")
        self.store.write.assert_not_called()

    def test_offline_preview_no_io_and_no_side_effects(self):
        with patch.object(self.store, "read") as read:
            self.assertEqual(self.start.preview({"hdrNits": 90, FLAG: True}), (api.Change(NITS, 120, 90),))
        read.assert_not_called()
        self.assertEqual(self.start[NITS], 120)
        self.store.write.assert_not_called()

    def test_demo_no_files_no_native_and_no_stdout(self):
        with contextlib.redirect_stdout(io.StringIO()) as output, patch.object(Path, "mkdir") as mkdir:
            with patch("madvr_autonet._transport.AutoNet") as connect, api.demo() as client:
                client.apply(PRESET, snapshot=client.read())
                self.assertIsNone(client.last_backup)
            connect.assert_not_called()
        self.assertEqual(output.getvalue(), "")
        mkdir.assert_not_called()

    def test_demo_readonly(self):
        with api.demo(write=False) as client:
            before = client.read()
            self.assertTrue(before.preview(PRESET))
            self.assertRaises(api.ReadOnlyError, client.apply, PRESET, snapshot=before)
            with self.assertRaises(api.ReadOnlyError), client.temporary(PRESET, snapshot=before):
                self.fail("Read-only trial ran")
            self.assertRaises(api.ReadOnlyError, client.undo)
            self.assertEqual(before, client.read())

    def test_live_defaults_to_readonly_and_never_falls_back(self):
        with patch("madvr_autonet._transport.AutoNet", return_value=_demo.Demo()):
            with api.connect() as client:
                self.assertTrue(client.read_only)
                self.assertRaises(api.ReadOnlyError, client.apply, PRESET, snapshot=client.read())
        with patch("madvr_autonet._transport.AutoNet", side_effect=api.TransportError("No player")):
            self.assertRaises(api.TransportError, api.connect)
        self.assertRaises(TypeError, api.connect, write="yes")

    def test_client_lifetime_and_snapshot_ownership(self):
        with api.demo() as other:
            self.assertRaises(api.IdentityError, self.client.apply, PRESET, snapshot=other.read())
        self.assertRaises(api.MadVRError, other.read)
        self.assertRaises(api.MadVRError, other.__enter__)
        other.close()
        self.store.write.assert_not_called()

    def test_validate_entire_batch(self):
        for changes in (
            {},
            {**PRESET, "hdrNits": 19},
            {"hdrNits": 10001},
            {"hdrNits": False},
            {"hdrNits": "60"},
            {"autoQueueSize": 1},
            {"hdrMode": "unknown"},
            {"hdrNits": 50, NITS: 50},
            {"hdrNits": 50, "hdrMode": "auto"},
            {"hdrNits": 50, "/root/config/secret": True},
        ):
            with self.subTest(changes=changes), self.assertRaises(api.SettingError):
                self.client.apply(changes, snapshot=self.start)
        self.store.write.assert_not_called()

    def test_batch_noop_undo_and_no_more_history(self):
        saved = self.client.apply(PRESET, snapshot=self.start)
        self.assertEqual(saved.revision, self.start.revision + 1)
        self.assertEqual({key: saved[key] for key in PRESET}, PRESET)
        self.assertEqual(saved, self.client.apply(PRESET, snapshot=saved))
        self.store.write.assert_called_once()
        reset = self.client.undo()
        self.assertEqual(reset.revision, self.start.revision + 2)
        self.assertEqual(reset.settings, self.start.settings)
        self.assertRaises(api.ConflictError, self.client.undo)
        self.assertEqual(self.store.write.call_count, 2)

    def test_temporary_exception_and_prior_undo(self):
        permanent = self.client.apply({"hdrNits": 80}, snapshot=self.start)
        with self.assertRaises(KeyboardInterrupt):
            with self.client.temporary(PRESET, snapshot=permanent) as trial:
                self.assertEqual(trial["hdrNits"], 75)
                self.assertEqual(self.client.read(), trial)
                self.assertRaises(api.ConflictError, self.client.apply, PRESET, snapshot=trial)
                self.assertRaises(api.ConflictError, self.client.close)
                self.assertRaises(api.ConflictError, self.client.undo)
                raise KeyboardInterrupt
        self.assertEqual(self.client.read().settings, permanent.settings)
        self.assertEqual(self.client.undo().settings, self.start.settings)
        self.assertEqual(self.store.write.call_count, 4)

    def test_temporary_noop(self):
        with self.client.temporary({"hdrNits": 120}, snapshot=self.start) as unchanged:
            self.assertEqual(unchanged, self.start)
        self.store.write.assert_not_called()

    def test_stale_even_at_same_revision(self):
        self.store.raw = _codec.edit_many(self.store.raw, {FLAG: ("true", "false")})
        self.assertRaises(api.ConflictError, self.client.apply, PRESET, snapshot=self.start)
        self.store.write.assert_not_called()

    def test_undo_preserves_independent_fields(self):
        self.client.apply({"hdrNits": 90}, snapshot=self.start)
        self.store.raw = _codec.edit_many(self.store.raw, {FLAG: ("true", "false")})
        restored = self.client.undo()
        self.assertEqual(restored[NITS], 120)
        self.assertFalse(restored[FLAG])

    def test_temporary_conflict_no_partial_overwrite(self):
        with self.assertRaises(api.RestoreError):
            with self.client.temporary(PRESET, snapshot=self.start):
                self.store.raw = _codec.edit_many(self.store.raw, {NITS: ("75", "65")})
        current = self.client.read()
        self.assertEqual(current[NITS], 65)
        self.assertFalse(current[FLAG])
        self.store.write.assert_called_once()

    def test_undo_rejects_switch_or_conflicting_edit(self):
        self.client.apply({"hdrNits": 90}, snapshot=self.start)
        self.store.raw = _codec.edit_many(self.store.raw, {NITS: ("90", "70")})
        self.assertRaises(api.ConflictError, self.client.undo)
        replace_tree(self.store, lambda root: root["folders"][0]["folders"][0].update(name="Different"))
        self.assertRaises(api.IdentityError, self.client.undo)
        self.store.write.assert_called_once()

    def test_active_alias_and_inactive_read_only_path(self):
        def add_display(root):
            devices = root["folders"][0]["folders"]
            other = copy.deepcopy(devices[0])
            other.update(id="OTHER", name="Other display")
            other["folders"][0]["props"].update(active=False, render_target=False)
            devices.insert(0, other)

        replace_tree(self.store, add_display)
        s = self.client.read()
        inactive = NITS.replace("SIMULATED", "OTHER")
        self.assertEqual(len(s.find("hdrNits")), 2)
        self.assertEqual(s.setting("hdrNits").path, NITS)
        self.assertFalse(s.setting(inactive).editable)
        self.assertRaises(api.SettingError, s.preview, {inactive: 95})
        self.assertEqual(self.client.apply({"hdrNits": 42}, snapshot=s)[inactive], 120)

    def test_ambiguous_display_blocks_all_changes(self):
        def duplicate(root):
            devices = root["folders"][0]["folders"]
            devices.append(copy.deepcopy(devices[0]))

        replace_tree(self.store, duplicate)
        s = self.client.read()
        self.assertIsNone(s.target)
        self.assertEqual(len(s.find("hdrNits")), 2)
        self.assertRaises(api.SettingError, s.setting, NITS)
        self.assertRaises(api.IdentityError, self.client.apply, {FLAG: False}, snapshot=s)
        self.store.write.assert_not_called()

    def test_inactive_render_target_allows_scoped_reads_but_no_write(self):
        def stale_flag(root):
            devices = root["folders"][0]["folders"]
            other = copy.deepcopy(devices[0])
            other.update(id="OTHER", name="Inactive")
            other["folders"][0]["props"].update(active=False, render_target=True)
            devices[0]["folders"][0]["props"].update(render_target=False)
            devices.append(other)

        replace_tree(self.store, stale_flag)
        s = self.client.read()
        self.assertIsNone(s.target)
        self.assertIn("render_target is inactive", s.target_issue)
        monitor = self.client.renderer.monitor
        item = s.setting("hdrNits", display=monitor)
        self.assertEqual(item.value, 120)
        self.assertEqual(s.find("hdrNits", display="SIMULATED"), (item,))
        self.assertFalse(item.editable)
        self.assertRaises(api.SettingError, s.setting, NITS, display="OTHER")
        self.assertRaises(api.IdentityError, s.find, "hdrNits", display="UNKNOWN")
        self.assertRaises(api.IdentityError, self.client.apply, {item.path: 70}, snapshot=s)
        self.store.write.assert_not_called()

    def test_ambiguous_alias_but_exact_path_ok(self):
        def duplicate(root):
            basic, dither = root["folders"][1]["folders"]
            dither["values"].append(basic["values"][0])

        replace_tree(self.store, duplicate)
        s = self.client.read()
        self.assertRaises(api.SettingError, s.setting, "autoQueueSize")
        self.assertEqual(s.preview({FLAG: False}), (api.Change(FLAG, True, False),))

    def test_wrong_mode_and_unknown_version(self):
        after = self.client.apply({"hdrMode": "auto"}, snapshot=self.start)
        self.assertFalse(after.setting(NITS).editable)
        self.assertRaises(api.SettingError, self.client.apply, {NITS: 80}, snapshot=after)
        with patch.dict(_demo.Demo.hello, mvrVersion="unknown"), api.demo() as other:
            self.assertFalse(any(f.editable for f in other.read().settings))
            self.assertRaises(api.SettingError, other.apply, PRESET, snapshot=other.read())
