#!/usr/bin/env python3
"""
battery-charge-behaviour.py: Waybar custom/battery module and charge_behaviour cycler.
Outputs JSON {text, tooltip, class} by default, or cycles
/sys/class/power_supply/BAT0/charge_behaviour when invoked with `cycle`.
"""
import json
from pathlib import Path
import re
import subprocess
import sys

DEFAULT_MODES = ["auto", "inhibit-charge", "force-discharge"]
LABELS = {
    "auto": ("Auto", "Normal charging and discharging", "battery-good"),
    "inhibit-charge": ("Inhibit Charge", "AC power only (charging paused)", "battery-caution"),
    "force-discharge": ("Force Discharge", "Forcing battery discharge", "battery-low"),
}
CHARGING_ICONS = ["󰢜", "󰂆", "󰂇", "󰂈", "󰢝", "󰂉", "󰢞", "󰂊", "󰂋", "󰂅"]
DEFAULT_ICONS = ["󰁺", "󰁻", "󰁼", "󰁽", "󰁾", "󰁿", "󰂀", "󰂁", "󰂂", "󰁹"]
NOTIFY_REPLACE_ID = "9912"


def find_battery_dir() -> Path | None:
    bat0 = Path("/sys/class/power_supply/BAT0")
    if bat0.exists():
        return bat0
    psy = Path("/sys/class/power_supply")
    if psy.exists():
        for candidate in sorted(psy.glob("BAT*")):
            return candidate
    return None


def read_state(path: Path) -> tuple[list[str], str]:
    raw = path.read_text().strip()
    tokens = raw.split()
    modes = [t.strip("[]") for t in tokens if t.strip("[]")]
    match = re.search(r"\[([^\]]+)\]", raw)
    current = match.group(1) if match else (modes[0] if modes else "auto")
    return (modes or DEFAULT_MODES), current


def notify(summary: str, body: str, icon: str = "battery", urgency: str = "low") -> None:
    subprocess.run(
        [
            "notify-send",
            "-a", "Battery",
            "-r", NOTIFY_REPLACE_ID,
            "-u", urgency,
            "-t", "2500",
            "-i", icon,
            summary,
            body,
        ],
        check=False,
    )


def cycle_mode() -> int:
    bat = find_battery_dir()
    path = (bat / "charge_behaviour") if bat else None
    if path is None or not path.exists():
        notify("Battery Charge Mode", "No charge_behaviour sysfs file found", "dialog-error", "normal")
        return 1

    modes, current = read_state(path)
    try:
        idx = modes.index(current)
        next_mode = modes[(idx + 1) % len(modes)]
    except ValueError:
        next_mode = modes[0]

    try:
        path.write_text(next_mode + "\n")
    except PermissionError:
        notify(
            "Battery Charge Mode",
            f"Permission denied writing to {path}. Configure udev rule with sudo.",
            "dialog-error",
            "normal",
        )
        return 1
    except OSError as exc:
        notify("Battery Charge Mode", f"Failed to set {next_mode}: {exc}", "dialog-error", "normal")
        return 1

    title, desc, icon = LABELS.get(next_mode, (next_mode, f"Mode set to {next_mode}", "battery"))
    notify(f"Battery: {title}", desc, icon)
    return 0


def pick_icon(capacity: int, status: str) -> str:
    if status == "Full":
        return "󰂅"
    idx = min(max(capacity, 0), 99) // 10
    icons = CHARGING_ICONS if status == "Charging" else DEFAULT_ICONS
    return icons[idx]


def get_waybar_payload() -> dict:
    bat = find_battery_dir()
    if bat is None:
        return {"text": "N/A", "tooltip": "No battery found", "class": "critical"}

    try:
        capacity = int((bat / "capacity").read_text().strip())
    except Exception:
        capacity = 0

    try:
        status = (bat / "status").read_text().strip()
    except Exception:
        status = "Unknown"

    cb_path = bat / "charge_behaviour"
    if cb_path.exists():
        _, mode = read_state(cb_path)
    else:
        mode = "unknown"

    icon = pick_icon(capacity, status)
    text = f"{capacity}% {icon}"

    classes: list[str] = []
    if status == "Charging":
        classes.append("charging")
    elif status == "Full":
        classes.append("plugged")

    if capacity <= 15:
        classes.append("critical")
    elif capacity <= 30:
        classes.append("warning")
    elif capacity >= 80:
        classes.append("good")

    title, desc, _ = LABELS.get(mode, (mode, "", "battery"))
    tooltip = f"Charge Mode: {mode} ({title})"
    if desc:
        tooltip += f"\n{desc}"
    tooltip += f"\nStatus: {status} ({capacity}%)\nClick to cycle mode"

    return {"text": text, "tooltip": tooltip, "class": classes}


def main() -> int:
    if len(sys.argv) > 1 and sys.argv[1] == "cycle":
        return cycle_mode()

    print(json.dumps(get_waybar_payload()))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
