#!/usr/bin/env python3
"""Read only Niri events. Never print titles, app names or keyboard input."""
import json
import subprocess
import sys
import time


def trace(events):
    windows, desks = {}, {}
    start = time.monotonic()

    def report(message):
        print(f"{time.monotonic()-start:6.2f}  {message}", flush=True)

    for line in events:
        event = json.loads(line)
        if "WorkspacesChanged" in event:
            current = {}
            for d in event["WorkspacesChanged"]["workspaces"]:
                key = d["id"]
                pos = (d["output"], d["idx"])
                current[key] = pos
                if key in desks and desks[key] != pos:
                    report(f"Смена позиции стола #{key}  {desks[key]} → {pos}")
                if d["is_focused"]:
                    report(f"Фокус на столе #{key}  {pos}")
            desks = current
        if "WorkspaceActivated" in event:
            d = event["WorkspaceActivated"]
            key = d["id"]
            report(f"Активирован стол #{key}  {desks.get(key)}")
        if "WindowFocusChanged" in event:
            report(f"Фокус окна → {event['WindowFocusChanged']['id']}")
        if "WindowClosed" in event:
            windows.pop(event["WindowClosed"]["id"], None)
        if "WindowsChanged" in event:
            entries = event["WindowsChanged"]["windows"]
            windows = {w["id"]: windows.get(w["id"]) for w in entries}
        elif "WindowOpenedOrChanged" in event:
            entries = [event["WindowOpenedOrChanged"]["window"]]
        else:
            continue
        for w in entries:
            key, dest = w["id"], w["workspace_id"]
            old = windows.get(key)
            if dest is None:
                continue
            if old is None:
                report(f"Окно #{key} на столе #{dest}")
            elif old != dest:
                report(f"ПЕРЕНОС окна #{key}  стол #{old} → #{dest}")
            windows[key] = dest


if __name__ == "__main__":
    print("Прокрутите Win+Shift+колёсико, затем Win+PageDown и Win+PageUp. Ctrl+C завершает проверку.", flush=True)
    with subprocess.Popen(["niri", "msg", "-j", "event-stream"], stdout=subprocess.PIPE) as proc:
        try:
            trace(proc.stdout)
            sys.exit(proc.wait())
        except KeyboardInterrupt:
            pass
        finally:
            proc.terminate()
