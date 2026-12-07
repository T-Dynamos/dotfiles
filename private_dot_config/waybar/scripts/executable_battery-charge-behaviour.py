#!/usr/bin/env python3
"""
battery-charge-behaviour.py: Cycle /sys/class/power_supply/BAT0/charge_behaviour
between available modes (auto, inhibit-charge, force-discharge).
"""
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
NOTIFY_REPLACE_ID = "9912"


def find_charge_behaviour_file() -> Path | None:
    bat0 = Path("/sys/class/power_supply/BAT0/charge_behaviour")
    if bat0.exists():
        return bat0
    psy = Path("/sys/class/power_supply")
    if psy.exists():
        for candidate in sorted(psy.glob("BAT*/charge_behaviour")):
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
    path = find_charge_behaviour_file()
    if path is None:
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


def main() -> int:
    if len(sys.argv) > 1 and sys.argv[1] == "cycle":
        return cycle_mode()

    path = find_charge_behaviour_file()
    if path is None:
        print("unavailable")
        return 1
    _, current = read_state(path)
    print(current)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
