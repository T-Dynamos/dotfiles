#!/usr/bin/env python3
"""
power-profile.py: Combined Power Profile & Battery Charge/Discharge Time for Waybar.
Formats as `{time} {icon}` (or `{icon}` when idle/full) with click-to-cycle power profiles.
"""
import json
import os
from pathlib import Path
import re
import signal
import subprocess
import sys
import time

BOOST_PATH = Path("/sys/devices/system/cpu/cpufreq/boost")
ULTRA_STATE_PATH = Path.home() / ".cache" / "ryzenadj-ultra"
STOCK_LIMITS_PATH = Path.home() / ".cache" / "ryzenadj-stock.json"
STATUS_CACHE_PATH = Path.home() / ".cache" / "ryzenadj-status.json"
MONITOR_PID_PATH = Path.home() / ".cache" / "ryzenadj-monitor.pid"
MONITOR_SCRIPT = Path(__file__).with_name("ryzenadj-monitor.py")
RYZENADJ_BIN = "/usr/local/bin/ryzenadj"
LIMIT_KEYS = ("stapm-limit", "fast-limit", "slow-limit", "tctl-temp", "apu-skin-temp")
STATUS_CACHE_TTL = 3.0
TOLERANCE = 0.5
TARGET_LIMITS = {
    "ultra-saver": {
        "stapm-limit": 6.0,
        "fast-limit": 8.0,
        "slow-limit": 6.0,
        "tctl-temp": 60.0,
        "apu-skin-temp": 38.0,
    },
    "ultra-performance": {
        "stapm-limit": 40.0,
        "fast-limit": 40.0,
        "slow-limit": 35.0,
        "tctl-temp": 90.0,
        "apu-skin-temp": 48.0,
    },
}
ULTRA_SAVER_RYZENADJ_ARGS = [
    "--stapm-limit=6000",
    "--fast-limit=8000",
    "--slow-limit=6000",
    "--tctl-temp=60",
    "--apu-skin-temp=38",
]
ULTRA_RYZENADJ_ARGS = [
    "--stapm-limit=40000",
    "--fast-limit=40000",
    "--slow-limit=35000",
    "--tctl-temp=90",
    "--apu-skin-temp=48",
]
ORDER = ["ultra-saver", "power-saver", "balanced", "performance", "ultra-performance"]
ICONS = {
    "ultra-saver": "<span color='#2DD4BF'>\U000f1055</span>",
    "power-saver": "<span color='#52DF9A'></span>",
    "balanced": "<span color='#63D3FF'></span>",
    "performance": "<span color='#FF716C'></span>",
    "ultra-performance": "<span color='#FF4D4D'></span>",
}


def get_ultra_state():
    try:
        return ULTRA_STATE_PATH.read_text().strip() == "1"
    except Exception:
        return False


def set_ultra_state(enabled: bool):
    try:
        ULTRA_STATE_PATH.parent.mkdir(parents=True, exist_ok=True)
        ULTRA_STATE_PATH.write_text("1" if enabled else "0")
    except Exception:
        pass


def apply_ryzenadj(args):
    if not Path(RYZENADJ_BIN).exists():
        return
    subprocess.run(
        ["sudo", "-n", RYZENADJ_BIN, *args],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        check=False,
    )


def save_stock_limits():
    """Snapshot current ryzenadj limits before entering an ultra mode."""
    if not Path(RYZENADJ_BIN).exists():
        return
    try:
        res = subprocess.run(
            ["sudo", "-n", RYZENADJ_BIN, "-i"],
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
        if res.returncode != 0:
            return
        limits = {}
        for line in res.stdout.splitlines():
            m = re.match(r"^\|\s*[^|]+\|\s*([0-9]+(?:\.[0-9]+)?)\s*\|\s*([a-z0-9-]+)\s*\|$", line)
            if m and m.group(2).strip() in LIMIT_KEYS:
                limits[m.group(2).strip()] = float(m.group(1))
        if limits:
            STOCK_LIMITS_PATH.parent.mkdir(parents=True, exist_ok=True)
            STOCK_LIMITS_PATH.write_text(json.dumps(limits))
    except Exception:
        pass


def restore_stock_limits():
    """Restore saved stock ryzenadj limits when leaving an ultra mode."""
    if not STOCK_LIMITS_PATH.exists():
        return
    try:
        limits = json.loads(STOCK_LIMITS_PATH.read_text())
        args = []
        for k, v in limits.items():
            if k not in LIMIT_KEYS:
                continue
            val = int(round(float(v) * 1000)) if "limit" in k else int(round(float(v)))
            if val > 0:
                args.append(f"--{k}={val}")
        if args:
            apply_ryzenadj(args)
        STOCK_LIMITS_PATH.unlink(missing_ok=True)
    except Exception:
        pass


def get_monitor_pid() -> int | None:
    try:
        pid = int(MONITOR_PID_PATH.read_text().strip())
        os.kill(pid, 0)
        return pid
    except Exception:
        return None


def is_monitor_running() -> bool:
    return get_monitor_pid() is not None


def read_ryzenadj_metrics(use_cache: bool = True) -> dict[str, float] | None:
    """Parse key limits and live values from `ryzenadj -i`, with a short cache."""
    if use_cache and STATUS_CACHE_PATH.exists():
        try:
            cached = json.loads(STATUS_CACHE_PATH.read_text())
            if time.time() - float(cached.get("ts", 0)) < STATUS_CACHE_TTL:
                data = cached.get("metrics")
                if isinstance(data, dict) and data:
                    return data
        except Exception:
            pass

    if not Path(RYZENADJ_BIN).exists():
        return None

    try:
        res = subprocess.run(
            ["sudo", "-n", RYZENADJ_BIN, "-i"],
            capture_output=True,
            text=True,
            timeout=4,
            check=False,
        )
    except Exception:
        return None
    if res.returncode != 0:
        return None

    name_map = {
        "STAPM LIMIT": "stapm-limit",
        "STAPM VALUE": "stapm-value",
        "PPT LIMIT FAST": "fast-limit",
        "PPT VALUE FAST": "fast-value",
        "PPT LIMIT SLOW": "slow-limit",
        "PPT VALUE SLOW": "slow-value",
        "THM LIMIT CORE": "tctl-temp",
        "THM VALUE CORE": "tctl-value",
        "STT LIMIT APU": "apu-skin-temp",
        "STT VALUE APU": "apu-skin-value",
    }
    metrics: dict[str, float] = {}
    for line in res.stdout.splitlines():
        m = re.match(r"^\|\s*([^|]+?)\s*\|\s*([0-9]+(?:\.[0-9]+)?)\s*\|", line)
        if m:
            label = m.group(1).strip()
            if label in name_map:
                metrics[name_map[label]] = float(m.group(2))

    if metrics:
        try:
            STATUS_CACHE_PATH.parent.mkdir(parents=True, exist_ok=True)
            STATUS_CACHE_PATH.write_text(json.dumps({"ts": time.time(), "metrics": metrics}))
        except Exception:
            pass
    return metrics if metrics else None


def invalidate_status_cache():
    try:
        STATUS_CACHE_PATH.unlink(missing_ok=True)
    except Exception:
        pass


def start_monitor():
    if not MONITOR_SCRIPT.exists() or is_monitor_running():
        return
    try:
        subprocess.Popen(
            [sys.executable, str(MONITOR_SCRIPT)],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
            close_fds=True,
        )
    except Exception:
        pass


def stop_monitor():
    try:
        pid = int(MONITOR_PID_PATH.read_text().strip())
        os.kill(pid, signal.SIGTERM)
    except Exception:
        pass
    try:
        MONITOR_PID_PATH.unlink(missing_ok=True)
    except Exception:
        pass


def get_boost():
    try:
        if BOOST_PATH.exists():
            return BOOST_PATH.read_text().strip() == "1"
    except Exception:
        pass
    return True


def set_boost(enabled: bool):
    val = "1" if enabled else "0"
    try:
        BOOST_PATH.write_text(val)
        return
    except PermissionError:
        pass
    subprocess.run(
        ["sudo", "-n", "sh", "-c", f"echo {val} > {BOOST_PATH}"],
        stderr=subprocess.DEVNULL,
        check=False,
    )


def get_profile():
    base = "balanced"
    state_file = Path("/var/lib/power-profiles-daemon/state.ini")
    if state_file.exists():
        try:
            for line in state_file.read_text().splitlines():
                if line.startswith("Profile="):
                    val = line.split("=", 1)[1].strip()
                    if val in ("power-saver", "balanced", "performance"):
                        base = val
                        break
        except Exception:
            pass
    else:
        try:
            res = subprocess.run(
                [
                    "gdbus", "call", "--system", "--dest", "net.hadess.PowerProfiles",
                    "--object-path", "/net/hadess/PowerProfiles",
                    "--method", "org.freedesktop.DBus.Properties.Get",
                    "net.hadess.PowerProfiles", "ActiveProfile"
                ],
                capture_output=True, text=True, timeout=1
            )
            val = res.stdout.strip().strip("(),<>'\" ")
            if val in ("power-saver", "balanced", "performance"):
                base = val
        except Exception:
            pass

    if base == "power-saver" and not get_boost():
        return "ultra-saver"
    if base == "performance" and get_ultra_state():
        return "ultra-performance"
    return base


def cycle_profile():
    curr = get_profile()
    try:
        idx = ORDER.index(curr)
        nxt = ORDER[(idx + 1) % len(ORDER)]
    except ValueError:
        nxt = "power-saver"

    if nxt == "ultra-saver":
        stop_monitor()
        if curr not in ("ultra-saver", "ultra-performance"):
            save_stock_limits()
        set_ultra_state(False)
        subprocess.run(["powerprofilesctl", "set", "power-saver"], check=False)
        set_boost(False)
        apply_ryzenadj(ULTRA_SAVER_RYZENADJ_ARGS)
    elif nxt == "ultra-performance":
        if curr not in ("ultra-saver", "ultra-performance"):
            save_stock_limits()
        set_boost(True)
        subprocess.run(["powerprofilesctl", "set", "performance"], check=False)
        set_ultra_state(True)
        apply_ryzenadj(ULTRA_RYZENADJ_ARGS)
        start_monitor()
    else:
        stop_monitor()
        set_ultra_state(False)
        set_boost(True)
        subprocess.run(["powerprofilesctl", "set", nxt], check=False)
        if curr in ("ultra-saver", "ultra-performance"):
            restore_stock_limits()
    invalidate_status_cache()


def get_battery_time():
    psy = Path("/sys/class/power_supply")
    if not psy.exists():
        return "", ""

    for bat in sorted(psy.glob("BAT*")):
        status_file = bat / "status"
        status = status_file.read_text().strip() if status_file.exists() else ""
        capacity_file = bat / "capacity"
        capacity = int(capacity_file.read_text().strip()) if capacity_file.exists() else 0

        if status in ("Full", "Not charging", "") or (status == "Charging" and capacity >= 100):
            return "", "idle"

        energy_file = bat / "energy_now"
        energy_full_file = bat / "energy_full"
        power_file = bat / "power_now"

        charge_file = bat / "charge_now"
        charge_full_file = bat / "charge_full"
        current_file = bat / "current_now"

        now, full, rate = 0, 0, 0

        if energy_file.exists() and power_file.exists():
            try:
                now = int(energy_file.read_text().strip())
                full = int(energy_full_file.read_text().strip()) if energy_full_file.exists() else now
                rate = int(power_file.read_text().strip())
            except Exception:
                pass
        elif charge_file.exists() and current_file.exists():
            try:
                now = int(charge_file.read_text().strip())
                full = int(charge_full_file.read_text().strip()) if charge_full_file.exists() else now
                rate = int(current_file.read_text().strip())
            except Exception:
                pass

        if rate < 100000:
            return "", "idle"

        if status == "Discharging":
            hours_float = now / rate
            if hours_float > 50:
                return "", "discharging"
            hrs = int(hours_float)
            mins = int((hours_float - hrs) * 60)
            if hrs == 0 and mins == 0:
                text = "<1m"
            elif hrs == 0:
                text = f"{mins}m"
            else:
                text = f"{hrs}h {mins:02d}m"
            return text, "discharging"
        elif status == "Charging":
            if full <= now:
                return "", "idle"
            hours_float = (full - now) / rate
            if hours_float > 50:
                return "", "charging"
            hrs = int(hours_float)
            mins = int((hours_float - hrs) * 60)
            if hrs == 0 and mins == 0:
                return "", "idle"
            text = f"{mins}m" if hrs == 0 else f"{hrs}h {mins:02d}m"
            return text, "charging"

    return "", ""


def main():
    if len(sys.argv) > 1 and sys.argv[1] in ("cycle", "next"):
        cycle_profile()
        return

    prof = get_profile()
    boost_on = get_boost()
    time_str, bat_st = get_battery_time()
    icon = ICONS.get(prof, "")

    if time_str:
        display_text = f"{time_str} {icon}"
    else:
        display_text = icon

    tooltip_lines = [
        f"Power Profile: {prof}",
        f"CPU Boost: {'On' if boost_on else 'Off'}",
    ]

    overwritten = False
    metrics = read_ryzenadj_metrics(use_cache=True)
    if metrics:
        target = TARGET_LIMITS.get(prof)
        if target:
            drifted = []
            for key, want in target.items():
                if key in metrics and abs(metrics[key] - want) > TOLERANCE:
                    unit = "°C" if "temp" in key else "W"
                    drifted.append(f"{key} {metrics[key]:.0f}{unit}≠{want:.0f}{unit}")
            if drifted:
                overwritten = True
                tooltip_lines.append(f"Limits: ⚠ Overwritten ({', '.join(drifted[:2])})")
            else:
                tooltip_lines.append("Limits: ✔ Applied")
        else:
            tooltip_lines.append("Limits: Stock / PPD managed")

        def fmt_pair(val_k: str, lim_k: str, unit: str) -> str | None:
            if lim_k not in metrics:
                return None
            if val_k in metrics:
                return f"{metrics[val_k]:.1f}{unit} / {metrics[lim_k]:.0f}{unit}"
            return f"{metrics[lim_k]:.0f}{unit}"

        for label, vk, lk, unit in (
            ("STAPM", "stapm-value", "stapm-limit", "W"),
            ("Fast PPT", "fast-value", "fast-limit", "W"),
            ("Slow PPT", "slow-value", "slow-limit", "W"),
            ("CPU Temp", "tctl-value", "tctl-temp", "°C"),
            ("Skin Temp", "apu-skin-value", "apu-skin-temp", "°C"),
        ):
            pair = fmt_pair(vk, lk, unit)
            if pair:
                tooltip_lines.append(f"  {label}: {pair}")
    else:
        tooltip_lines.append("Limits: Unavailable (ryzenadj -i failed)")

    if prof == "ultra-performance":
        pid = get_monitor_pid()
        if pid:
            tooltip_lines.append(f"Watchdog: Active (PID {pid})")
        else:
            tooltip_lines.append("Watchdog: Stopped")

    if bat_st == "charging" and time_str:
        tooltip_lines.append(f"Battery: Charging ({time_str} to full)")
    elif bat_st == "discharging" and time_str:
        tooltip_lines.append(f"Battery: Discharging ({time_str} left)")
    elif bat_st == "idle":
        tooltip_lines.append("Battery: Fully charged / AC connected")

    tooltip_lines.append("Click: Switch profile")

    classes = [prof]
    if bat_st:
        classes.append(bat_st)
    if overwritten:
        classes.append("overwritten")

    out = {
        "text": display_text,
        "tooltip": "\n".join(tooltip_lines),
        "class": " ".join(classes),
    }
    print(json.dumps(out))


if __name__ == "__main__":
    main()
