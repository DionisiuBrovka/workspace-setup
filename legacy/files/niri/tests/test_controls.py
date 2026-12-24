"""Simulate menu selections without accessing the live desktop."""
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock, patch, call

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "config/niri"))
import controls


class Controls(unittest.TestCase):
    def setUp(self):
        for name in ("execute", "output", "settings"):
            mock = patch.object(controls, name)
            setattr(self, name, mock.start())
            self.addCleanup(mock.stop)

    def test_cancel(self):
        controls.show("controls", Mock(return_value=None), None, None)
        self.execute.assert_not_called()
        self.output.assert_not_called()

    def test_window_focus_never_moves(self):
        self.output.side_effect = [
            json.dumps([dict(id=4, idx=2, output="HDMI-A-1")]),
            json.dumps([dict(id=16, workspace_id=4, is_focused=False, title="Example"),
                        dict(id=19, workspace_id=None, is_focused=True, app_id="Test")])]
        pick = Mock(return_value=1)
        controls.windows(pick)
        self.assertIn("HDMI-A-1 · 2", pick.call_args.args[1][1])
        self.execute.assert_called_once_with("niri", "msg", "action", "focus-window", "--id", "16")

    def test_capture_clipboard(self):
        with patch.object(controls.time, "sleep"):
            controls.capture(Mock(return_value=3))
        self.execute.assert_called_once_with("niri", "msg", "action", "screenshot-window",
                                             "--write-to-disk", "false")

    def test_microphone(self):
        device = dict(mute=True, volume={"mono": {"value_percent": "20%"}})
        devices = [dict(device, name=name) for name in ("A.monitor", "B", "C")]
        self.output.side_effect = [json.dumps(devices), "B"] * 3
        pick = Mock(side_effect=[1, 4, 3, None])
        controls.audio(pick, "source")
        self.assertNotIn("A.monitor", str(pick.call_args))
        self.assertEqual(self.execute.call_args_list, [
            call("pactl", "set-source-volume", "B", "50%"),
            call("pactl", "set-default-source", "C")])

    def test_bluetooth_disconnect_cancelled(self):
        row = "Device 11:22:33:44:55:66 Keyboard"
        self.output.side_effect = ["Powered: yes", row, row]
        controls.bluetooth(Mock(side_effect=[0, None]))
        self.execute.assert_not_called()

    def test_network_copy(self):
        self.output.return_value = json.dumps([dict(ifname="lan", addr_info=[dict(local="192.0.2.1")])])
        controls.network(Mock(return_value=0))
        self.execute.assert_any_call("wl-copy", input=b"192.0.2.1")

    def test_player_selection(self):
        self.output.side_effect = ["A\nB", "test", "Playing", "test", "Paused"]
        controls.media(Mock(side_effect=[1, 0, None]))
        self.execute.assert_called_once_with("playerctl", "--player=B", "play-pause")

    def test_resources(self):
        with patch.object(controls.sp, "Popen") as start:
            controls.resources(Mock(return_value=4))
            start.assert_called_once_with(["gnome-system-monitor"], start_new_session=True)


if __name__ == "__main__":
    unittest.main()
