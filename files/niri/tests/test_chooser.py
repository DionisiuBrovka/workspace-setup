"""Check portal selection and the isolated GTK theme without starting a portal."""
import configparser
from pathlib import Path
import shlex
import subprocess
import unittest

CONFIG = Path(__file__).resolve().parents[1] / "config"


class FileChooser(unittest.TestCase):
    def test_only_niri_chooser_changes(self):
        def read(path):
            parser = configparser.ConfigParser()
            parser.optionxform = str
            parser.read(path)
            return dict(parser["preferred"])

        name = "xdg-desktop-portal/niri-portals.conf"
        shipped = read(Path("/usr/share") / name)
        shipped["org.freedesktop.impl.portal.FileChooser"] = "gtk;"
        self.assertEqual(read(CONFIG / name), shipped)
        self.assertEqual(list((CONFIG / "xdg-desktop-portal").glob("*")), [CONFIG / name])

    def test_gtk_environment(self):
        conf = CONFIG / "systemd/user/xdg-desktop-portal-gtk.service.d/80-niri-chooser.conf"
        command = shlex.split(conf.read_text().split("ExecStart=:", 1)[1])
        self.assertEqual(command[:2], ["/bin/sh", "-c"])
        self.assertTrue(command[2].endswith("exec /usr/libexec/xdg-desktop-portal-gtk"))
        command[2] = command[2].replace("exec /usr/libexec/xdg-desktop-portal-gtk",
                                       'printf "%s|%s|%s" "$GTK_THEME" "$XDG_DATA_DIRS" "$GTK_USE_PORTAL"')
        for desktop in ("niri", "GNOME", "GNOME:GNOME-Classic", "other", ""):
            env = dict(HOME="/home/test name", GTK_THEME="original", GTK_USE_PORTAL="1",
                       XDG_DATA_DIRS="/usr/share", XDG_CURRENT_DESKTOP=desktop)
            result = subprocess.check_output(command, env=env, text=True)
            if desktop == "niri":
                self.assertEqual(result, "FiraNiriChooser|/home/test name/.config/niri:/usr/share|")
            else:
                self.assertEqual(result, "original|/usr/share|1")
