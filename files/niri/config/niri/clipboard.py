#!/usr/bin/env python3
"""History is private to the login session. wl-paste supplies CLIPBOARD_STATE."""
import fcntl
import json
import os
from pathlib import Path
import subprocess as sp
import sys
import tempfile
import time

root = Path(os.environ["XDG_RUNTIME_DIR"]) / "niri-clipboard"
root.mkdir(mode=0o700, exist_ok=True)
history = root / "history.json"
script = Path(__file__).resolve()
ttl = 3600


def edit(action="read", value=None):
    with (root / "edit.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if action == "clear":
            history.unlink(missing_ok=True)
            return []
        now = time.time()
        rows = []
        if history.exists():
            try:
                raw = json.loads(history.read_text())
                stamp = history.stat().st_mtime
                # Migrate the original string-only history without extending its lifetime.
                rows = [[stamp, item] if isinstance(item, str) else item for item in raw]
                rows = [[t, text] for t, text in rows if 0 <= now-t < ttl and isinstance(text, str)]
            except (TypeError, ValueError):
                rows = []
        if action in ("add", "delete"):
            rows = [entry for entry in rows if entry[1] != value]
        if action == "add":
            rows.insert(0, [now, value])
        rows = rows[:50]
        if not rows:
            history.unlink(missing_ok=True)
        elif action != "read" or raw != rows:
            with tempfile.NamedTemporaryFile(dir=root, mode="w", delete=False) as tmp:
                json.dump(rows, tmp, ensure_ascii=False)
            os.replace(tmp.name, history)
        return [entry[1] for entry in rows]


def watch():
    with (root / "watch.lock").open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return
        proc = sp.Popen(["wl-paste", "--type", "text", "--no-newline", "--watch", script, "store"])
        try:
            while True:
                edit()
                try:
                    sys.exit(proc.wait(timeout=60))
                except sp.TimeoutExpired:
                    continue
        finally:
            proc.terminate()


def menu(choose):
    items = edit()
    if not items:
        sp.run(["notify-send", "Буфер обмена", "История пока пуста"])
        return
    rows = [" ".join(s.split())[:180] for s in items]
    index = choose("История буфера", rows + ["Удалить запись…", "Очистить историю…"], "")
    if index is None:
        return
    if index == len(items):
        chosen = choose("Какую запись удалить?", rows, "")
        if chosen is not None:
            edit("delete", items[chosen])
    elif index == len(items)+1:
        if choose("Очистить историю?", ["Отмена", "Очистить"], "") == 1:
            edit("clear")
    elif items[index] in edit():
        sp.run(["wl-copy", "--type", "text/plain;charset=utf-8"], input=items[index].encode(), check=True)


if __name__ == "__main__":
    os.umask(0o077)
    action = sys.argv[1]
    if action == "store" and os.getenv("CLIPBOARD_STATE", "data") == "data":
        data = sys.stdin.buffer.read(65537)
        if len(data) <= 65536 and data.strip() and b"\0" not in data:
            edit("add", data.decode("utf-8", errors="replace"))
    elif action == "watch":
        watch()
    elif action == "clear":
        edit("clear")
    elif action in ("menu", "handy"):
        os.execv(script.with_name("desktop.py"), ["desktop.py", "clipboard" if action == "menu" else action])
