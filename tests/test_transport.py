"""No DLL or player: fake process pipes and synthetic persisted state."""

import contextlib
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import madvr_autonet as api
from madvr_autonet import _codec, _demo, _transport, _writes


class TransportTests(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch.object(_transport, "verify_installation"))
        self.ctx = self.enterContext(patch.object(_transport.mp, "get_context")).return_value
        self.identity = (1, 10, {"mvrVersion": "0.92.17.0", "monitorName": "Display"})
        self.raw = _demo.simulation()

    def connect(self, *sessions):
        self.pipes = []
        for replies in sessions:
            pipe = Mock()
            pipe.recv.side_effect = [(True, r) for r in replies]
            self.pipes.append(pipe)
        self.ctx.Pipe.side_effect = [(p, contextlib.nullcontext()) for p in self.pipes]
        channel = _transport.AutoNet(Path("."))
        self.addCleanup(channel.close)
        return channel

    def test_timeout_marker_read(self):
        c = self.connect([self.identity, (1, b"?")], [self.identity, (-1, self.raw)])
        self.assertEqual(c.read(), self.raw)
        self.pipes[0].close.assert_called_once()

    def test_deadline_terminates_hung_worker(self):
        c = self.connect([self.identity], [self.identity, (-1, self.raw)])
        self.pipes[0].poll.return_value = False
        self.assertEqual(c.read(), self.raw)
        self.ctx.Process.return_value.terminate.assert_called_once()

    def test_read_retries_only_once(self):
        c = self.connect([self.identity, (-1, b"-")], [self.identity, (0, b"")])
        self.assertRaises(api.TransportError, c.read)
        self.assertEqual(self.ctx.Pipe.call_count, 2)

    def test_reconnect_to_other_instance_rejected(self):
        other = (1, 11, self.identity[2])
        c = self.connect([self.identity, (-1, b"?")], [other])
        self.assertRaises(api.IdentityError, c.read)
        self.pipes[1].send.assert_not_called()

    def test_timeout_never_retries_a_write(self):
        c = self.connect([self.identity, (-1, b"?")])
        self.assertRaises(api.TransportError, c.write, self.raw)
        self.pipes[0].send.assert_called_once()
        self.assertEqual(self.ctx.Pipe.call_count, 1)


class WriteTests(unittest.TestCase):
    def setUp(self):
        self.directory = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.store = _demo.Demo()
        self.start = self.store.raw
        self.channel = Mock(wraps=self.store)
        self.channel.pid = self.channel.instance = 0
        self.channel.hello = self.store.hello.copy()
        self.client = self.enterContext(api.Client(self.channel, write=True, backup_dir=self.directory))
        self.snap = self.client.read()
        self.delay = self.enterContext(patch.object(_writes.time, "sleep"))

    def apply(self):
        return self.client.apply({"hdrNits": 85}, snapshot=self.snap)

    def test_live_style_backup_and_stale_file(self):
        self.channel.saved_sources.side_effect = lambda: (self.start, self.store.raw)
        self.assertEqual(self.apply()["hdrNits"], 85)
        backup = self.client.last_backup
        self.assertEqual(backup.parent, self.directory)
        for name in ("live", "disk", "hkcu"):
            self.assertEqual((backup / f"{name}.bin").read_bytes(), self.start)
        self.assertEqual(self.client.undo()["hdrNits"], 120)
        self.assertNotEqual(backup, self.client.last_backup)

    def test_same_revision_saved_disagreement_and_no_sources(self):
        other = _codec.edit_many(self.start, {self.snap.setting("hdrNits").path: ("120", "70")})
        for sources in ((None, None), (self.start, other), (other, self.start)):
            self.channel.saved_sources.return_value = sources
            self.assertRaises(api.ConflictError, self.apply)
        self.channel.write.assert_not_called()
        self.assertFalse(list(self.directory.iterdir()))

    def test_last_minute_source_change_aborts(self):
        self.channel.saved_sources.side_effect = [(None, self.start), (self.start, self.start)]
        self.assertRaises(api.ConflictError, self.apply)
        self.channel.write.assert_not_called()

    def test_backup_failure_aborts_before_send(self):
        with patch.object(_writes, "_backup", side_effect=PermissionError("denied")):
            self.assertRaises(api.MadVRError, self.apply)
        self.channel.write.assert_not_called()

    def test_lost_reply_but_commit_verified(self):
        def lost(data):
            self.store.write(data)
            self.channel.read.side_effect = [self.start, self.store.raw]
            raise api.TransportError("lost reply")

        self.channel.write.side_effect = lost
        self.assertEqual(self.apply()["hdrNits"], 85)
        self.channel.write.assert_called_once()
        self.delay.assert_called_once()

    def test_unconfirmed_blocks_until_explicit_read(self):
        self.channel.write.side_effect = api.TransportError("lost reply")
        self.assertRaises(api.UnconfirmedWrite, self.apply)
        self.assertRaises(api.ConflictError, self.apply)
        self.channel.write.assert_called_once()
        self.assertEqual(self.client.read(), self.snap)

    def test_ack_alone_is_not_verification(self):
        self.channel.write.return_value = None
        self.assertRaises(api.UnconfirmedWrite, self.apply)
        self.channel.write.assert_called_once()

    def test_live_committed_but_persistence_missing(self):
        self.channel.saved_sources.return_value = (self.start, None)
        self.assertRaisesRegex(api.UnconfirmedWrite, "persistence", self.apply)
        self.assertEqual(self.client.read()["hdrNits"], 85)
        self.channel.write.assert_called_once()

    def test_target_bit_may_clear_on_import(self):
        def clear_target(data):
            doc = _codec.parse_settings(data)
            device = doc["root"]["folders"][0]["folders"][0]
            device["folders"][0]["props"]["render_target"] = False
            self.store.write(data[: _codec.HEADER.size] + _codec._rebuild(doc["root"]))

        self.channel.write.side_effect = clear_target
        saved = self.apply()
        self.assertFalse(saved.target.render_target)
        self.assertEqual(saved.target.id, self.snap.target.id)
        self.assertEqual(self.client.undo()["hdrNits"], 120)

    def test_restore_timeout_never_replays_write(self):
        with self.assertRaises(api.RestoreError):
            with self.client.temporary({"hdrNits": 60}, snapshot=self.snap):
                self.channel.write.side_effect = api.TransportError("lost reply")
        self.assertEqual(self.channel.write.call_count, 2)
