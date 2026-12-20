#!/usr/bin/env python3
"""One controller for Fuzzel menus and panel actions."""
import fcntl
import json
import os
from pathlib import Path
import select
import signal
import subprocess as sp
import sys

import clipboard

base = Path(__file__).resolve().parent
runtime = clipboard.root
menu_state = runtime / "menu.json"
launcher = ["fuzzel", "--config=" + str(base / "fuzzel.ini"), "--anchor=center"]


def run_menu(kind, args, data=None):
    # Serialize only the handoff, so a second invocation can close the first one.
    with (runtime / "menu.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if menu_state.exists():
            previous, pid = json.loads(menu_state.read_text())
            try:
                fd = os.pidfd_open(pid)
                try:
                    cmd = Path(f"/proc/{pid}/cmdline").read_bytes().split(b"\0")
                    if os.fsencode(launcher[1]) in cmd and Path(os.fsdecode(cmd[0])).name == "fuzzel":
                        signal.pidfd_send_signal(fd, signal.SIGTERM)
                        select.select([fd], [], [], 1)
                        if previous == kind:
                            return None
                finally:
                    os.close(fd)
            except (ProcessLookupError, FileNotFoundError):
                pass
            finally:
                menu_state.unlink(missing_ok=True)
        if kind == "close":
            return None
        proc = sp.Popen(launcher + args, stdin=sp.PIPE, stdout=sp.PIPE, text=True)
        tmp = menu_state.with_suffix(".tmp")
        tmp.write_text(json.dumps([kind, proc.pid]))
        tmp.replace(menu_state)
    out, _ = proc.communicate(data)
    with (runtime / "menu.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if menu_state.exists() and json.loads(menu_state.read_text())[1] == proc.pid:
            menu_state.unlink()
    if proc.returncode == 0 and out.strip().isdigit():
        return int(out)


def choose(title, rows, icon="", width=52):
    args = ["--dmenu", "--index", "--only-match", "--no-icons", "--select-index=0",
            "--prompt=" + icon + "  ", "--placeholder=" + title,
            f"--width={width}", f"--lines={min(len(rows), 10)}"]
    text = "\n".join(" ".join(row.split()) for row in rows) + "\n"
    index = run_menu(sys.argv[1], args, text)
    if index is not None and 0 <= index < len(rows):
        return index


def lock_screen():
    # A failed cleanup must never prevent gtklock from starting.
    try:
        clipboard.edit("clear")
        run_menu("close", [])
    finally:
        sp.run(["gtklock", "-d"], check=True)


def power():
    rows = ["   Заблокировать", "   Спящий режим", "   Выйти из сеанса…",
            "   Перезагрузить…", "   Выключить…"]
    index = choose("Питание и сеанс", rows, width=30)
    if index is None:
        return
    if index == 0:
        lock_screen()
    elif index == 1:
        sp.run(["systemctl", "suspend"], check=True)
    else:
        label = ["Выйти из сеанса", "Перезагрузить компьютер", "Выключить компьютер"][index-2]
        if choose(label + "?", ["Отмена", label], width=30) == 1:
            cmd = [["niri", "msg", "action", "quit", "--skip-confirmation"],
                   ["systemctl", "reboot"], ["systemctl", "poweroff"]][index-2]
            sp.run(cmd, check=True)


def notifications():
    active = json.loads(sp.check_output(["makoctl", "list", "-j"]))
    notices = active + json.loads(sp.check_output(["makoctl", "history", "-j"]))
    quiet = "do-not-disturb" in sp.check_output(["makoctl", "mode"], text=True).splitlines()
    rows = ["Включить уведомления" if quiet else "Не беспокоить", "Скрыть текущие уведомления"]
    for msg in notices:
        rows.append(f"{msg.get('app_name') or 'Система'} · {msg.get('summary') or msg.get('body') or '…'}")
    index = choose("Уведомления", rows, "", 62)
    if index == 0:
        sp.run(["makoctl", "mode", "-t", "do-not-disturb"], check=True)
    elif index == 1:
        sp.run(["makoctl", "dismiss", "--all"], check=True)
    elif index is not None:
        msg = notices[index-2]
        choose("Уведомление", [msg.get("summary") or "…"] +
               (msg.get("body") or "").splitlines(), "", 76)


def handy_status():
    streams = json.loads(sp.check_output(["pactl", "-f", "json", "list", "source-outputs"]))
    for stream in streams:
        props = stream.get("properties", {})
        if str(stream.get("corked")).lower() in ("true", "yes", "1"):
            continue
        if any("handy" in str(props.get(k, "")).lower() for k in
               ("application.process.binary", "application.name", "application.id", "node.name")):
            print("  Handy")
            return
    print("")


def main(action):
    if action in ("controls", "sound", "mic", "media", "windows", "capture", "network", "resources", "bluetooth"):
        import controls
        controls.show(action, choose, notifications, power)
    elif action == "apps":
        run_menu("apps", [])
    elif action == "clipboard":
        clipboard.menu(choose)
    elif action == "power":
        power()
    elif action == "notifications":
        notifications()
    elif action == "lock":
        lock_screen()
    elif action == "handy":
        try:
            os.execlp("handy", "handy", "--start-hidden", "--toggle-transcription")
        except FileNotFoundError:
            sp.run(["notify-send", "Диктовка", "Установите Handy для голосового ввода."])
    elif action == "handy-status":
        handy_status()
    else:
        raise SystemExit(2)


if __name__ == "__main__":
    main(sys.argv[1])
