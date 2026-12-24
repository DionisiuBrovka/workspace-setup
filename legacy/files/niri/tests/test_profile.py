"""No connection to a compositor or real session actions is needed."""
import contextlib
import io
import json
import os
from pathlib import Path
import runpy
import shutil
import subprocess as sp
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "config/niri"
sys.path.insert(0, str(SRC))


class Profile(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        home = self.home = Path(tmp.name)
        env = patch.dict(os.environ, HOME=str(home), NIRI_SETUP_OFFLINE="1",
                         XDG_RUNTIME_DIR=str(home), PYTHONDONTWRITEBYTECODE="1")
        env.start()
        self.addCleanup(env.stop)
        self.niri = home / ".config/niri"
        self.niri.mkdir(parents=True)
        self.entry = self.niri / "config.kdl"
        self.entry.write_text("binds { Mod+T { spawn \"kitty\"; }; }\n")
        import clipboard
        clipboard.root = home
        clipboard.history = home / "history.json"
        self.clip = clipboard

    def setup_cmd(self, mode):
        result = sp.run([ROOT/"setup.sh", mode], text=True, capture_output=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        return result.stdout

    def test_components_and_rollback(self):
        old = self.entry.read_bytes()
        archive = self.niri / "waybar-backup.12345678"
        archive.mkdir()
        (archive/"copy").write_bytes(old)
        self.setup_cmd("apply")
        self.assertFalse(archive.exists())
        self.assertIn("совпадают", self.setup_cmd("apply"))
        wheel = self.niri / "wheel.kdl"
        defaults = wheel.read_text()
        wheel.write_text(defaults.replace("90", "120"))
        (self.niri/"style.css").write_text("/* local */")
        self.setup_cmd("panel")
        self.assertIn("120", wheel.read_text())
        self.setup_cmd("wheel")
        self.assertEqual(defaults, wheel.read_text())
        self.setup_cmd("rollback")
        self.assertIn("120", wheel.read_text())
        self.setup_cmd("rollback")
        self.assertEqual((self.niri/"style.css").read_text(), "/* local */")
        self.setup_cmd("rollback")
        self.assertEqual(self.entry.read_bytes(), old)
        self.assertEqual((archive/"copy").read_bytes(), old)
        self.assertFalse(wheel.exists())

    def test_incomplete_backup_stops_before_restore(self):
        wheel = self.niri / "wheel.kdl"
        wheel.write_text("// original")
        self.setup_cmd("apply")
        current = self.entry.read_bytes()
        record = next(self.home.glob(".local/state/niri-setup/*/files.json"))
        saved = record.parent / "niri/wheel.kdl"
        for damage in ("changed", "missing"):
            with self.subTest(damage=damage):
                if damage == "changed":
                    saved.write_text("// damaged")
                else:
                    saved.unlink()
                result = sp.run([ROOT/"setup.sh", "rollback"], text=True, capture_output=True)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("Повреждена резервная копия", result.stderr)
                self.assertEqual(self.entry.read_bytes(), current)
                self.assertTrue(record.exists())

    def test_legacy_rollback(self):
        old = self.entry.read_bytes()
        self.setup_cmd("apply")
        record = next(self.home.glob(".local/state/niri-setup/*/files.json"))
        record.write_text(json.dumps(list(json.loads(record.read_text()))))
        self.setup_cmd("rollback")
        self.assertEqual(self.entry.read_bytes(), old)
        self.assertFalse((self.niri/"wheel.kdl").exists())

    def test_symlink_directory(self):
        outside = self.home / "outside"
        outside.mkdir()
        (self.home/".config/kitty").symlink_to(outside)
        result = sp.run([ROOT/"setup.sh", "apply"], text=True, capture_output=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("символическую ссылку", result.stderr)
        self.assertEqual(list(outside.iterdir()), [])
        self.assertFalse((self.niri/"wheel.kdl").exists())

    def test_diff_permissions_and_archive(self):
        self.setup_cmd("apply")
        script = self.niri / "desktop.py"
        script.chmod(0o644)
        archive = self.niri / "waybar-backup.abcdefgh"
        archive.mkdir()
        diff = self.setup_cmd("diff")
        self.assertIn("desktop.py: права 644", diff)
        self.assertIn(archive.name, diff)
        self.assertTrue(archive.exists())
        self.assertFalse(os.access(script, os.X_OK))

    def test_wheel_only_focus(self):
        data = (SRC/"wheel.kdl").read_text()
        self.assertNotIn("move-", data)
        for key, action in [("Mod+WheelScrollUp", "focus-column-left"),
                            ("Mod+WheelScrollDown", "focus-column-right"),
                            ("Mod+Shift+WheelScrollUp", "focus-workspace-up"),
                            ("Mod+Shift+WheelScrollDown", "focus-workspace-down")]:
            lines = [line for line in data.splitlines() if key in line]
            self.assertEqual(len(lines), 1)
            self.assertIn(action, lines[0])
        self.assertNotIn("move-window-up-or-to-workspace", (SRC/"binds.kdl").read_text())

    def test_trace_distinguishes_renumbering(self):
        trace = runpy.run_path(str(ROOT/"tools/trace-workspaces.py"))["trace"]
        def desk(idx):
            return {"WorkspacesChanged":{"workspaces":[dict(id=10, idx=idx, output="DP-2", is_focused=True)]}}
        events = [desk(2), {"WindowsChanged":{"windows":[dict(id=7,workspace_id=10,title="secret")]}},
                  desk(1), {"WorkspaceActivated":{"id":11}},
                  {"WindowOpenedOrChanged":{"window":dict(id=7,workspace_id=11)}}]
        result = io.StringIO()
        with contextlib.redirect_stdout(result):
            trace(map(json.dumps, events))
        text = result.getvalue()
        self.assertEqual(text.count("ПЕРЕНОС"), 1)
        self.assertIn("Смена позиции", text)
        self.assertNotIn("secret", text)

    def test_clipboard(self):
        clip = self.clip
        clip.edit("add", "first")
        clip.edit("add", "second")
        clip.edit("add", "first")
        self.assertEqual(clip.edit(), ["first", "second"])
        clip.menu(unittest.mock.Mock(side_effect=[2, 0]))
        self.assertEqual(clip.edit(), ["second"])
        for flag in ["sensitive", "clear", "unknown"]:
            sp.run([SRC/"clipboard.py","store"], input=b"private",
                   env=dict(os.environ, CLIPBOARD_STATE=flag), check=True)
        self.assertFalse((self.home/"niri-clipboard/history.json").exists())
        with patch("time.time", return_value=time.time()+3700):
            self.assertEqual(clip.edit(), [])
        self.assertFalse(clip.history.exists())

    def test_power_needs_confirmation(self):
        import desktop
        for index, expected in [(2, "niri"), (3, "systemctl"), (4, "systemctl")]:
            for answer in (None, 0, 1):
                with patch.object(desktop, "choose", side_effect=[index, answer]), patch.object(sp, "run") as call:
                    desktop.power()
                    if answer == 1:
                        self.assertEqual(call.call_args.args[0][0], expected)
                    else:
                        call.assert_not_called()

    def test_lock_even_if_cleanup_fails(self):
        import desktop
        with patch.object(desktop, "run_menu"), patch.object(self.clip, "edit", side_effect=OSError), patch.object(sp,"run") as call:
            with self.assertRaises(OSError):
                desktop.lock_screen()
            call.assert_called_once_with(["gtklock", "-d"], check=True)

    def test_menu_handoff(self):
        import desktop
        runtime = self.home
        state = runtime / "menu.json"
        # Test handoff with a stand-in process, never touching the session's Fuzzel.
        child = sp.Popen(["fuzzel", "-c", "read -r entry", desktop.launcher[1]],
                         executable="/bin/bash", stdin=sp.PIPE, stderr=sp.DEVNULL)
        try:
            state.write_text(json.dumps(["apps", child.pid]))
            with patch.object(desktop, "runtime", runtime), patch.object(desktop, "menu_state", state):
                with patch.object(sp, "Popen") as start:
                    desktop.run_menu("apps", [])
                    start.assert_not_called()
        finally:
            child.terminate()
            child.communicate()

    def test_notifications(self):
        import desktop
        replies = [b'[]', b'[{"app_name":"Mail","summary":"hello","body":"world"}]', "default"]
        with patch.object(sp,"check_output",side_effect=replies), patch.object(desktop,"choose",side_effect=[2,None]) as choose:
            desktop.notifications()
        self.assertIn("world", choose.call_args.args[1])

    def test_handy(self):
        import desktop
        for state, expected in [(False, True), (True, False)]:
            data = [dict(corked=state, properties={"application.process.binary":"handy"})]
            result = io.StringIO()
            with patch.object(sp, "check_output", return_value=json.dumps(data)), contextlib.redirect_stdout(result):
                desktop.handy_status()
            self.assertEqual("Handy" in result.getvalue(), expected)


if __name__ == "__main__":
    unittest.main()
