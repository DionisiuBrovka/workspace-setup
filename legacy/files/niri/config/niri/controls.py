"""Quick actions for the existing Fuzzel menu controller."""
import json
import os
from pathlib import Path
import re
import shutil
import subprocess as sp
import time


def output(*args):
    return sp.check_output(args, text=True, timeout=3, stderr=sp.PIPE).strip()


def execute(*args, **kwargs):
    sp.run(args, check=True, timeout=15, stdout=sp.DEVNULL, stderr=sp.DEVNULL, **kwargs)


def settings(panel):
    sp.Popen(["gnome-control-center", panel], env=dict(os.environ, XDG_CURRENT_DESKTOP="GNOME"),
             start_new_session=True)


def audio(choose, kind):
    mic = kind == "source"
    icon, title = ("", "Микрофон") if mic else ("", "Звук")
    while True:
        devices = json.loads(output("pactl", "-f", "json", "list", kind + "s"))
        devices = [d for d in devices if not (mic and d["name"].endswith(".monitor"))]
        if not devices:
            if choose("Устройств нет", ["Настройки звука"], icon) == 0:
                settings("sound")
            return
        current = output("pactl", "get-default-" + kind)
        device = next((d for d in devices if d["name"] == current), None)
        rows = []
        if device:
            channel = next(iter(device["volume"].values()))
            level = channel["value_percent"]
            rows += [("Включить" if device["mute"] else "Отключить") + "  ·  " + level,
                     "Громкость  ·  " + level + "   "]
        start = len(rows)
        rows += [("●  " if d == device else "○  ") + (d.get("description") or d["name"]) for d in devices]
        rows.append("  Настройки звука")
        index = choose(title, rows, icon, 58)
        if index is None:
            return
        if index == len(rows) - 1:
            settings("sound")
            return
        if index >= start:
            selected = devices[index-start]["name"]
            if selected != current:
                execute("pactl", "set-default-" + kind, selected)
        elif index == 0:
            execute("pactl", "set-" + kind + "-mute", current, "toggle")
        else:
            levels = [10, 20, 30, 40, 50, 60, 70, 80, 90, 100]
            options = ["■" * (v//10) + "·" * (10-v//10) + f"   {v}%" for v in levels]
            choice = choose(f"{title} · сейчас {level}", options, icon, 32)
            if choice is not None:
                execute("pactl", "set-" + kind + "-volume", current, f"{levels[choice]}%")


def windows(choose):
    desks = {w["id"]: w for w in json.loads(output("niri", "msg", "-j", "workspaces"))}
    items = json.loads(output("niri", "msg", "-j", "windows"))
    items.sort(key=lambda w: (not w["is_focused"], w["workspace_id"] or 0, w["id"]))
    rows = []
    for window in items:
        desk = desks.get(window["workspace_id"], {})
        monitor = desk.get("output") or "—"
        label = window.get("title") or window.get("app_id") or "Окно"
        mark = "●" if window["is_focused"] else "○"
        rows.append(f"{mark}  {monitor} · {desk.get('idx', '—')}   {label}")
    if not rows:
        choose("Окна", ["Нет открытых окон"], "")
        return
    index = choose("Найти окно", rows, "", 72)
    if index is not None:
        execute("niri", "msg", "action", "focus-window", "--id", str(items[index]["id"]))


def capture(choose):
    options = [
        ("Выделить область", "screenshot"),
        ("Активное окно", "screenshot-window"),
        ("Текущий монитор", "screenshot-screen"),
        ("Окно · только в буфер", "screenshot-window", "--write-to-disk", "false"),
        ("Монитор · только в буфер", "screenshot-screen", "--write-to-disk", "false"),
    ]
    index = choose("Снимок экрана", [row[0] for row in options], "", 38)
    if index is not None:
        time.sleep(0.2)  # Let the launcher disappear before capturing the frame.
        execute("niri", "msg", "action", *options[index][1:])


def media(choose):
    try:
        players = output("playerctl", "--list-all").splitlines()
    except sp.CalledProcessError:
        players = []
    if not players:
        choose("Медиа", ["Нет активных плееров"], "")
        return
    index = 0 if len(players) == 1 else choose("Выбрать плеер", players, "")
    if index is None:
        return
    player = ["playerctl", "--player=" + players[index]]
    while True:
        try:
            track = output(*player, "metadata", "--format", "{{artist}} — {{title}}").strip(" —")
        except sp.CalledProcessError:
            track = ""
        playing = output(*player, "status") == "Playing"
        rows = ["  Пауза" if playing else "  Воспроизвести", "  Предыдущий трек", "  Следующий трек"]
        choice = choose(track or players[index], rows, "", 56)
        if choice is None:
            return
        execute(*player, ("play-pause", "previous", "next")[choice])


def bluetooth(choose):
    def devices(flag):
        text = output("bluetoothctl", "devices", flag)
        return dict(re.findall(r"^Device ([0-9A-Fa-f:]{17}) (.+)$", text, re.M))

    while True:
        enabled = "Powered: yes" in output("bluetoothctl", "show")
        paired = devices("Paired") if enabled else {}
        online = devices("Connected") if enabled else {}
        rows = [("●  " if mac in online else "○  ") + name for mac, name in paired.items()]
        rows += ["  Настройки и сопряжение", "Выключить Bluetooth…" if enabled else "Включить Bluetooth"]
        index = choose("Bluetooth · " + ("включён" if enabled else "выключен"), rows, "")
        if index is None:
            return
        if index == len(paired):
            settings("bluetooth")
            return
        if index < len(paired):
            mac = list(paired)[index]
            connected = mac in online
            if connected and choose("Отключить устройство?", ["Отмена", paired[mac]], "") != 1:
                return
            execute("bluetoothctl", "disconnect" if connected else "connect", mac)
        else:
            if enabled and choose("Отключить все устройства?", ["Отмена", "Выключить Bluetooth"], "") != 1:
                return
            execute("bluetoothctl", "power", "off" if enabled else "on")


def network(choose):
    interfaces = json.loads(output("ip", "-j", "-4", "addr", "show", "up", "scope", "global"))
    addresses = [(item["ifname"], a["local"]) for item in interfaces for a in item["addr_info"]]
    rows = [f"  {name}  ·  {ip}" for name, ip in addresses]
    rows.append("  Настройки сети")
    index = choose("Сеть · выбрать IP для копирования" if addresses else "Сеть", rows, "󰈀")
    if index == len(addresses):
        settings("network")
    elif index is not None:
        execute("wl-copy", input=addresses[index][1].encode())
        execute("notify-send", "Сеть", "IP-адрес скопирован")


def resources(choose):
    mem = {line.split(":")[0]: int(line.split()[1]) for line in Path("/proc/meminfo").read_text().splitlines()}
    disk = shutil.disk_usage(Path.home())
    minutes = int(float(Path("/proc/uptime").read_text().split()[0]) / 60)
    rows = [f"Память · занято {(mem['MemTotal']-mem['MemAvailable'])/2**20:.1f} из {mem['MemTotal']/2**20:.1f} ГиБ",
            f"Домашний раздел · свободно {disk.free/2**30:.1f} ГиБ",
            f"Средняя нагрузка за минуту · {os.getloadavg()[0]:.2f}",
            f"Время работы · {minutes//60} ч {minutes%60} мин",
            "  Открыть системный монитор"]
    if choose("Ресурсы компьютера", rows, "") == len(rows)-1:
        sp.Popen(["gnome-system-monitor"], start_new_session=True)


def show(action, choose, notifications, power):
    sections = {
        "sound": ("  Звук и устройства вывода", lambda: audio(choose, "sink")),
        "mic": ("  Микрофон и устройства ввода", lambda: audio(choose, "source")),
        "media": ("  Управление плеером", lambda: media(choose)),
        "network": ("󰈀  Сеть и IP-адреса", lambda: network(choose)),
        "windows": ("  Найти окно", lambda: windows(choose)),
        "capture": ("  Снимок экрана", lambda: capture(choose)),
        "resources": ("  Ресурсы компьютера", lambda: resources(choose)),
        "notifications": ("  Уведомления", notifications),
        "power": ("  Питание и сеанс", power),
    }
    if shutil.which("bluetoothctl") and any(Path("/sys/class/bluetooth").glob("hci*")):
        sections["bluetooth"] = ("  Bluetooth", lambda: bluetooth(choose))
    if action == "bluetooth" and action not in sections:
        sp.run(["notify-send", "Bluetooth", "Адаптер недоступен"])
        return
    if action == "controls":
        index = choose("Быстрые настройки", [pair[0] for pair in sections.values()], "", 40)
        if index is None:
            return
        action = list(sections)[index]
    try:
        sections[action][1]()
    except (OSError, sp.SubprocessError, KeyError, ValueError):
        sp.run(["notify-send", "Быстрые настройки", "Действие недоступно. Проверьте устройство или службу."])
