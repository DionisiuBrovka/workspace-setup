#!/usr/bin/env python3
"""Stage and validate a Niri profile, then install only the requested component."""
import argparse
import difflib
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import signal
import subprocess as sp
import sys
import tempfile
import time
import tomllib

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "config"
DEST = Path.home() / ".config"
STATE = Path.home() / ".local/state/niri-setup"
MAIN = "niri/config.kdl"
CHOOSER_CSS = "niri/themes/FiraNiriChooser/gtk-3.0/gtk.css"
PORTALS = "xdg-desktop-portal/niri-portals.conf"
GTK_SERVICE = "systemd/user/xdg-desktop-portal-gtk.service.d/80-niri-chooser.conf"
THEME = {CHOOSER_CSS, "niri/layout.kdl", "niri/rules.kdl", "niri/style.css", "niri/fuzzel.ini",
         "niri/mako.conf", "gtklock/style.css", "gtklock/config.ini",
         "kitty/kitty.conf", "kitty/desktop-niri.conf", "foot/foot.ini"}
PANEL = {"niri/waybar.json", "niri/style.css"}
RUNTIME = {"niri/controls.py", "niri/desktop.py", "niri/clipboard.py", "niri/dim.py"}
FILES = THEME | PANEL | RUNTIME | {PORTALS, GTK_SERVICE, MAIN, "niri/idle.conf", "niri/startup.kdl",
        "niri/workspaces.kdl", "niri/binds.kdl", "niri/wheel.kdl", "niri/input.kdl",
        "niri/outputs.kdl", "niri/fira-icons.py"}
ASSETS = {"background", "kitty/grain.png"}
# Only retire files from our earlier releases if the user has not edited them.
LEGACY = {
    "power-confirm.sh": "e3b84be6062096424dbbcc0b49e1453cb185f3c5c5e0aa9be5579c71aca775bc",
    "power-menu.sh": "1424754f8b5b26814bd70688d52854426bed1e685d3dcebd4c78c0801fdda79b",
    "power-menu.xml": "2275927a3f652259768a33bad4edd8f3cf43e59f30953b1f4deaeca24a5619bc",
}


def old_files():
    if not (DEST/"niri").is_dir():
        return
    for path in sorted((DEST/"niri").iterdir()):
        if path.is_symlink():
            continue
        if path.name in LEGACY:
            if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != LEGACY[path.name]:
                continue
        elif not re.fullmatch(r"(waybar-backup|config\.kdl\.before-wheel)\.[a-zA-Z0-9]{8}", path.name):
            continue
        yield path


def archive_old(backup, paths):
    for path in paths:
        folder = backup/"previous"
        folder.mkdir(exist_ok=True)
        path.rename(folder/path.name)


def unarchive(backup):
    for item in (backup/"previous").glob("*"):
        dest = DEST/"niri"/item.name
        if not dest.exists() and not dest.is_symlink():
            item.rename(dest)


def theme():
    values = tomllib.loads((ROOT / "theme.toml").read_text())
    for name in ("background", "text", "focus", "selection", "urgent", "accent"):
        if not isinstance(values.get(name), str) or not re.fullmatch("[0-9a-fA-F]{6}", values[name]):
            raise ValueError(f"Недопустимый цвет {name}")
    if not isinstance(values.get("font"), str) or not values["font"].strip():
        raise ValueError("Укажите font в theme.toml")
    if not (type(values.get("opacity")) in (float, int) and 0 < values["opacity"] <= 1
            and type(values.get("radius")) is int and type(values.get("ring_width")) is int
            and 0 <= values["radius"] <= 40
            and 1 <= values["ring_width"] <= 8):
        raise ValueError("Проверьте opacity, radius и ring_width в theme.toml")
    rgb = bytes.fromhex(values["background"])
    values.update(inner=max(0, values["radius"]-4), alpha="%02x" % round(255*values["opacity"]),
                  rgba="rgba(%d, %d, %d, %s)" % (*rgb, values["opacity"]),
                  config=DEST, wallpaper=(DEST / "background").as_uri())
    return values


def render(name, values):
    data = (SRC / name).read_text()
    return re.sub(r"@([a-z_]+)@", lambda m: str(values[m[1]]), data) if name in THEME else data


def check(stage):
    import gi
    gi.require_version("Gtk", "3.0")
    gi.require_version("GtkLayerShell", "0.1")
    from gi.repository import Gtk
    import cairo
    from gi.repository import GtkLayerShell
    for cmd in ("nautilus", "systemctl", "waybar", "gtklock", "wl-copy", "wl-paste", "swayidle", "swaybg",
                "mako", "makoctl", "pactl", "wpctl", "kitty", "playerctl", "systemd-run",
                "gnome-calendar", "gnome-control-center", "gnome-system-monitor", "ip", "lxpolkit", "notify-send"):
        if not shutil.which(cmd):
            raise ValueError(f"Отсутствует {cmd}")
    sp.run(["niri", "validate", "-c", stage / MAIN], check=True)
    sp.run(["fuzzel", "--check-config", "--config=" + str(stage / "niri/fuzzel.ini")], check=True)
    if shutil.which("foot"):
        sp.run(["foot", "-C", "-c", stage / "foot/foot.ini"], check=True)
    if not os.access("/usr/libexec/xdg-desktop-portal-gtk", os.X_OK):
        raise ValueError("Отсутствует xdg-desktop-portal-gtk")
    # The Adwaita import resolves icons through GdkScreen. On a headless check,
    # verify the resource and parse the local overrides without loading its icons.
    from gi.repository import Gdk, Gio
    if Gdk.Screen.get_default() is None:
        Gio.resources_lookup_data("/org/gtk/libgtk/theme/Adwaita/gtk-contained-dark.css", 0)
        css = (stage / CHOOSER_CSS).read_bytes().split(b"\n", 1)[1]
        Gtk.CssProvider().load_from_data(css)
    else:
        Gtk.CssProvider().load_from_path(str(stage / CHOOSER_CSS))
    for name in ("niri/style.css", "gtklock/style.css"):
        Gtk.CssProvider().load_from_path(str(stage / name))
    json.loads((stage / "niri/waybar.json").read_text())
    for name in THEME:
        if re.search(r"@[a-z_]+@", (stage/name).read_text()):
            raise ValueError(f"В файле {name} остались переменные темы")
    # Use an isolated nonexistent display so no actual idle action can run.
    parsed = sp.run(["swayidle", "-w", "-d", "-C", stage/"niri/idle.conf"],
                    env=dict(os.environ, WAYLAND_DISPLAY=str(stage/"no-display"), LC_ALL="C"),
                    text=True, capture_output=True, timeout=5)
    if "Loaded config" not in parsed.stderr:
        raise ValueError("Не удалось разобрать таймеры swayidle " + parsed.stderr)
    for name in ("niri/desktop.py", "niri/clipboard.py", "niri/dim.py"):
        if not (stage/name).stat().st_mode & 0o100:
            raise ValueError(f"Нет права на запуск {name}")
    for name in RUNTIME | {"niri/fira-icons.py"}:
        compile((stage / name).read_text(), name, "exec")
    # Parse Kitty settings without connecting to a running terminal.
    sp.run(["kitty", "+runpy", "from kitty.config import load_config; load_config('kitty/kitty.conf')"],
           cwd=stage, env=dict(os.environ, XDG_CURRENT_DESKTOP="niri"), check=True)
    print("Проверены Niri, Fuzzel, терминалы, JSON, CSS и скрипты.")


def build(stage):
    values = theme()
    for name in FILES:
        path = stage / name
        path.parent.mkdir(exist_ok=True, parents=True)
        path.write_text(render(name, values))
        path.chmod((SRC / name).stat().st_mode & 0o777)
    check(stage)


def replace(source, target):
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=target.parent, delete=False) as t:
        temp = Path(t.name)
    try:
        shutil.copy2(source, temp)
        os.replace(temp, target)
    finally:
        temp.unlink(missing_ok=True)


def changed(source, target):
    return (not target.exists() or source.read_bytes() != target.read_bytes()
            or (source.stat().st_mode ^ target.stat().st_mode) & 0o111)


def check_target(name):
    path = DEST
    for part in Path(name).parts:
        path /= part
        if path.is_symlink():
            raise ValueError(f"Не заменяю символическую ссылку {path}")
    if path.exists() and not path.is_file():
        raise ValueError(f"Ожидался обычный файл {path}")


def checksum(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def restore(backup, manifest):
    for name in reversed(manifest):
        if manifest[name] is not None:
            replace(backup / name, DEST / name)
        else:
            (DEST / name).unlink(missing_ok=True)


def refresh(names):
    if not os.getenv("NIRI_SOCKET") or os.getenv("NIRI_SETUP_OFFLINE"):
        return
    if "niri/style.css" in names or "niri/waybar.json" in names:
        for proc in Path("/proc").glob("[0-9]*"):
            try:
                if proc.stat().st_uid != os.getuid() or (proc/"comm").read_text().strip() != "waybar":
                    continue
                if os.fsencode(DEST/"niri/waybar.json") in (proc/"cmdline").read_bytes().split(b"\0"):
                    os.kill(int(proc.name), signal.SIGUSR2)
            except OSError:
                continue
    if "niri/mako.conf" in names:
        sp.run(["makoctl", "reload"], check=False)
    if GTK_SERVICE in names:
        sp.run(["systemctl", "--user", "daemon-reload"], check=False)
    if set(names) & {GTK_SERVICE, PORTALS, CHOOSER_CSS, "niri/startup.kdl", "niri/idle.conf", "niri/clipboard.py"}:
        print("Чтобы обновить службы сеанса и диалоги файлов, войдите в Niri заново.")


def install(stage, mode):
    selected = {"theme": THEME, "wheel": {"niri/wheel.kdl"}, "panel": PANEL}.get(mode, FILES).copy()
    full = mode in ("apply", "diff")
    for name in sorted(selected | (ASSETS if full else {MAIN})):
        check_target(name)
    if not full and (not (DEST / MAIN).exists() or
                     'include "wheel.kdl"' not in (DEST / MAIN).read_text()):
        raise ValueError("Для перехода на раздельные настройки сначала выполните ./setup.sh apply")
    for name in ASSETS:
        if full and not (DEST / name).exists():
            shutil.copy2(SRC / name, stage / name)
            selected.add(name)
    names = sorted((n for n in selected if changed(stage / n, DEST / n)), key=lambda n: (n == MAIN, n))
    old = list(old_files()) if full else []
    if mode == "diff":
        for path in old:
            print("В архив:", path.relative_to(DEST))
        for name in names:
            if (DEST/name).exists():
                current = (DEST/name).stat().st_mode & 0o777
                new = (stage/name).stat().st_mode & 0o777
                if current != new:
                    print(f"{name}: права {current:03o} → {new:03o}")
            if name in ASSETS:
                print("+", name)
                continue
            before = (DEST/name).read_text().splitlines(True) if (DEST/name).exists() else []
            sys.stdout.writelines(difflib.unified_diff(before, (stage/name).read_text().splitlines(True),
                                                       "профиль/"+name, "проект/"+name))
        return
    if not names and not old:
        print("Настройки уже совпадают.")
        return
    backup = Path(tempfile.mkdtemp(prefix=time.strftime("%Y%m%d-%H%M%S-"), dir=STATE))
    manifest = dict.fromkeys(names)
    for name in names:
        if (DEST/name).exists():
            (backup/name).parent.mkdir(exist_ok=True, parents=True)
            shutil.copy2(DEST/name, backup/name)
            manifest[name] = checksum(backup/name)
    print("Резервная копия", backup)
    try:
        for name in names:
            replace(stage/name, DEST/name)
        sp.run(["niri", "validate", "-c", DEST/MAIN], check=True)
        archive_old(backup, old)
        pending = backup/"files.tmp"
        pending.write_text(json.dumps(manifest))
        pending.replace(backup/"files.json")
    except BaseException:
        unarchive(backup)
        restore(backup, manifest)
        raise
    print("Установлено файлов", len(names))
    refresh(names)


def rollback():
    records = sorted(STATE.glob("*/files.json"), key=lambda p: p.stat().st_mtime_ns)
    if not records:
        raise ValueError("Нет установки для отката")
    record = records[-1]
    manifest = json.loads(record.read_text())
    # Older releases stored only a list of paths.
    if not isinstance(manifest, (dict, list)) or any(
            not isinstance(n, str) or n not in FILES | ASSETS for n in manifest):
        raise ValueError("Некорректный список файлов")
    legacy = isinstance(manifest, list)
    if legacy:
        print("Старая копия без контрольных сумм. Отсутствующие в ней файлы будут удалены из профиля.")
        manifest = dict.fromkeys(manifest)
    names = list(manifest)
    for name in names:
        check_target(name)
        source = record.parent/name
        if source.is_symlink() or (source.exists() and not source.is_file()):
            raise ValueError(f"Некорректная резервная копия {source}")
        digest = checksum(source) if source.exists() else None
        if legacy:
            manifest[name] = digest
        elif digest != manifest[name]:
            raise ValueError(f"Повреждена резервная копия {source}")
    if (record.parent/"previous").exists():
        check_target(MAIN)
    # Restore the previous entry point before removing no-longer-included files.
    unarchive(record.parent)
    restore(record.parent, manifest)
    record.rename(record.with_name("restored.json"))
    print("Восстановлена копия", record.parent)
    refresh(names)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("action", nargs="?", default="check",
                        choices=["check", "diff", "apply", "panel", "theme", "wheel", "rollback", "trace", "doctor"])
    mode = parser.parse_args().action
    if mode == "trace":
        os.execl(sys.executable, sys.executable, ROOT/"tools/trace-workspaces.py")
    if mode == "doctor":
        os.execl("/bin/bash", "bash", ROOT/"tools/doctor.sh")
    if mode in ("check", "diff"):
        with tempfile.TemporaryDirectory() as tmp:
            stage = Path(tmp)
            build(stage)
            if mode == "diff":
                install(stage, mode)
        return
    STATE.mkdir(parents=True, exist_ok=True, mode=0o700)
    with (STATE/"lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if mode == "rollback":
            rollback()
        else:
            with tempfile.TemporaryDirectory() as tmp:
                stage = Path(tmp)
                build(stage)
                install(stage, mode)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, ImportError, sp.SubprocessError) as err:
        sys.exit(f"Ошибка установки — {err}")
