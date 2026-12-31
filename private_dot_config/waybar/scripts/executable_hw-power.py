#!/usr/bin/env python3
"""
hw-power.py: Unified Waybar power profile, thermal monitor, and RyzenAdj watchdog.

Designed to avoid AMD SMU contention with amdgpu:
  - `power` and `temp` NEVER call `ryzenadj -i`; they read sysfs/hwmon plus
    the passive cache file written by `cycle` and `monitor`.
  - Every `ryzenadj` call is serialized with an exclusive flock (SMU_LOCK_PATH).
  - Rapid profile switches are serialized with CYCLE_LOCK_PATH and tracked with
    a monotonic generation counter so an exiting/sleeping watchdog can never
    reapply stale limits or clash with a new profile.

Subcommands:
  power    Emit Waybar JSON for custom/power-profile (default).
  temp     Emit Waybar JSON for custom/temperature (with cached Body/Skin STT).
  cycle    Cycle power profiles and manage stock snapshot / watchdog lifecycle.
  monitor  Run slow background RyzenAdj watchdog while ultra-performance is active.
"""
import fcntl
import json
import os
from pathlib import Path
import re
import signal
import subprocess
import sys
import time

SCRIPT_DIR = str(Path(__file__).resolve().parent)
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)
try:
    from battery_charge_curve import estimate_charge_minutes
except Exception:
    estimate_charge_minutes = None

BOOST_PATH = Path("/sys/devices/system/cpu/cpufreq/boost")
PPD_STATE_PATH = Path("/var/lib/power-profiles-daemon/state.ini")
RYZENADJ_BIN = "/usr/local/bin/ryzenadj"

CACHE_DIR = Path.home() / ".cache"
ULTRA_STATE_PATH = CACHE_DIR / "ryzenadj-ultra"
STOCK_LIMITS_PATH = CACHE_DIR / "ryzenadj-stock.json"
STATUS_CACHE_PATH = CACHE_DIR / "ryzenadj-status.json"
MONITOR_PID_PATH = CACHE_DIR / "ryzenadj-monitor.pid"
GEN_PATH = CACHE_DIR / "ryzenadj-gen"
SMU_LOCK_PATH = CACHE_DIR / "ryzenadj-smu.lock"
CYCLE_LOCK_PATH = CACHE_DIR / "ryzenadj-cycle.lock"

TOLERANCE = 0.5
POLL_INTERVAL = 20.0
REAPPLY_DELAY = 3.0
MIN_COOLDOWN = 20.0
MAX_BACKOFF = 60.0
CACHE_STALE_SEC = 60.0
NOTIFY_EXPIRE_MS = 4000
NOTIFY_REPLACE_ID = 91042

LIMIT_KEYS = ("stapm-limit", "fast-limit", "slow-limit", "tctl-temp", "apu-skin-temp")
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
ORDER = ["ultra-saver", "power-saver", "balanced", "performance", "ultra-performance"]
ICONS = {
    "ultra-saver": "<span color='#2DD4BF'>\U000f1055</span>",
    "power-saver": "<span color='#52DF9A'>\uf06c</span>",
    "balanced": "<span color='#63D3FF'>\uf24e</span>",
    "performance": "<span color='#FF716C'>\uf0e7</span>",
    "ultra-performance": "<span color='#FF4D4D'>\uf06d</span>",
}
METRIC_MAP = {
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

_stop = False


def _handle_stop(signum, frame):
    global _stop
    _stop = True


def _sleep_interruptible(seconds: float, expected_gen: int | None = None) -> bool:
    """Sleep in short slices. Returns False if signaled or generation changed."""
    deadline = time.monotonic() + seconds
    while not _stop:
        if expected_gen is not None and read_gen() != expected_gen:
            return False
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            return True
        time.sleep(min(0.25, remaining))
    return False


def _atomic_write(path: Path, text: str):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(f"{path.suffix}.tmp.{os.getpid()}")
    tmp.write_text(text)
    tmp.replace(path)


def read_gen() -> int:
    try:
        return int(GEN_PATH.read_text().strip())
    except Exception:
        return 0


def bump_gen() -> int:
    nxt = read_gen() + 1
    try:
        _atomic_write(GEN_PATH, str(nxt))
    except Exception:
        pass
    return nxt


def limits_to_args(limits: dict[str, float]) -> list[str]:
    args = []
    for k, v in limits.items():
        if k not in LIMIT_KEYS:
            continue
        val = int(round(float(v) * 1000)) if "limit" in k else int(round(float(v)))
        if val > 0:
            args.append(f"--{k}={val}")
    return args


def notify(
    title: str,
    body: str,
    urgency: str = "normal",
    icon: str = "utilities-system-monitor",
    timeout_ms: int = NOTIFY_EXPIRE_MS,
):
    try:
        subprocess.run(
            [
                "notify-send",
                "-u", urgency,
                "-i", icon,
                "-t", str(timeout_ms),
                "-r", str(NOTIFY_REPLACE_ID),
                "-e",
                "-a", "RyzenAdj Monitor",
                title,
                body,
            ],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            check=False,
            timeout=5,
        )
    except Exception:
        pass


def get_ultra_state() -> bool:
    try:
        return ULTRA_STATE_PATH.read_text().strip() == "1"
    except Exception:
        return False


def set_ultra_state(enabled: bool):
    try:
        _atomic_write(ULTRA_STATE_PATH, "1" if enabled else "0")
    except Exception:
        pass


def get_boost() -> bool:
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


def _with_smu_lock(fn, blocking: bool = True):
    """Serialize all ryzenadj calls so two processes never touch the SMU at once."""
    SMU_LOCK_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(SMU_LOCK_PATH, "a+") as lock_fd:
        flags = fcntl.LOCK_EX if blocking else (fcntl.LOCK_EX | fcntl.LOCK_NB)
        try:
            fcntl.flock(lock_fd.fileno(), flags)
        except BlockingIOError:
            return None
        try:
            return fn()
        finally:
            try:
                fcntl.flock(lock_fd.fileno(), fcntl.LOCK_UN)
            except Exception:
                pass


def apply_ryzenadj(args: list[str], blocking: bool = True) -> bool:
    if not args or not Path(RYZENADJ_BIN).exists():
        return False

    def _run() -> bool:
        try:
            res = subprocess.run(
                ["sudo", "-n", RYZENADJ_BIN, *args],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=5,
                check=False,
            )
            return res.returncode == 0
        except Exception:
            return False

    result = _with_smu_lock(_run, blocking=blocking)
    return bool(result)


def read_cached_metrics() -> tuple[dict[str, float] | None, float | None]:
    """Read passive cache only. Never invokes ryzenadj / SMU."""
    if not STATUS_CACHE_PATH.exists():
        return None, None
    try:
        cached = json.loads(STATUS_CACHE_PATH.read_text())
        data = cached.get("metrics")
        ts = float(cached.get("ts", 0))
        if isinstance(data, dict) and data and ts > 0:
            return data, max(0.0, time.time() - ts)
    except Exception:
        pass
    return None, None


def write_cached_metrics(metrics: dict[str, float]):
    try:
        _atomic_write(STATUS_CACHE_PATH, json.dumps({"ts": time.time(), "metrics": metrics}))
    except Exception:
        pass


def query_smu_metrics(blocking: bool = True) -> dict[str, float] | None:
    """Query `ryzenadj -i` under the SMU lock and update the passive cache."""
    if not Path(RYZENADJ_BIN).exists():
        return None

    def _run() -> dict[str, float] | None:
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

        metrics: dict[str, float] = {}
        for line in res.stdout.splitlines():
            m = re.match(r"^\|\s*([^|]+?)\s*\|\s*([0-9]+(?:\.[0-9]+)?)\s*\|", line)
            if m:
                label = m.group(1).strip()
                if label in METRIC_MAP:
                    metrics[METRIC_MAP[label]] = float(m.group(2))
        if metrics:
            write_cached_metrics(metrics)
        return metrics if metrics else None

    return _with_smu_lock(_run, blocking=blocking)


def find_drifted(metrics: dict[str, float], target: dict[str, float]) -> list[str]:
    drifted = []
    for key, want in target.items():
        if key not in metrics:
            continue
        actual = metrics[key]
        if abs(actual - want) > TOLERANCE:
            unit = "°C" if "temp" in key else "W"
            drifted.append(f"{key}: {actual:.0f}{unit} (want {want:.0f}{unit})")
    return drifted


def save_stock_limits_once():
    """Snapshot stock limits once before leaving a normal profile for an ultra mode."""
    if STOCK_LIMITS_PATH.exists():
        return
    metrics = query_smu_metrics(blocking=True)
    if not metrics:
        return
    limits = {k: metrics[k] for k in LIMIT_KEYS if k in metrics}
    if limits:
        try:
            _atomic_write(STOCK_LIMITS_PATH, json.dumps(limits))
        except Exception:
            pass


def restore_stock_limits():
    if not STOCK_LIMITS_PATH.exists():
        return
    try:
        limits = json.loads(STOCK_LIMITS_PATH.read_text())
        apply_ryzenadj(limits_to_args(limits), blocking=True)
        STOCK_LIMITS_PATH.unlink(missing_ok=True)
    except Exception:
        pass


def get_base_profile() -> str:
    if PPD_STATE_PATH.exists():
        try:
            for line in PPD_STATE_PATH.read_text().splitlines():
                if line.startswith("Profile="):
                    val = line.split("=", 1)[1].strip()
                    if val in ("power-saver", "balanced", "performance"):
                        return val
        except Exception:
            pass
    try:
        res = subprocess.run(
            [
                "gdbus", "call", "--system", "--dest", "net.hadess.PowerProfiles",
                "--object-path", "/net/hadess/PowerProfiles",
                "--method", "org.freedesktop.DBus.Properties.Get",
                "net.hadess.PowerProfiles", "ActiveProfile",
            ],
            capture_output=True, text=True, timeout=1,
        )
        val = res.stdout.strip().strip("(),<>'\" ")
        if val in ("power-saver", "balanced", "performance"):
            return val
    except Exception:
        pass
    return "balanced"


def get_profile() -> str:
    base = get_base_profile()
    if base == "power-saver" and not get_boost():
        return "ultra-saver"
    if base == "performance" and get_ultra_state():
        return "ultra-performance"
    return base


def get_monitor_pid() -> int | None:
    try:
        pid = int(MONITOR_PID_PATH.read_text().strip())
        os.kill(pid, 0)
        return pid
    except Exception:
        return None


def start_monitor(expected_gen: int):
    if get_monitor_pid() is not None:
        return
    try:
        subprocess.Popen(
            [sys.executable, str(Path(__file__).resolve()), "monitor", str(expected_gen)],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
            close_fds=True,
        )
    except Exception:
        pass


def stop_monitor(wait_sec: float = 1.0):
    try:
        old_pid = int(MONITOR_PID_PATH.read_text().strip())
    except Exception:
        return
    try:
        os.kill(old_pid, signal.SIGTERM)
    except ProcessLookupError:
        pass
    except Exception:
        return

    deadline = time.monotonic() + wait_sec
    while time.monotonic() < deadline:
        try:
            os.kill(old_pid, 0)
            time.sleep(0.05)
        except ProcessLookupError:
            break

    try:
        if MONITOR_PID_PATH.exists() and MONITOR_PID_PATH.read_text().strip() == str(old_pid):
            MONITOR_PID_PATH.unlink()
    except Exception:
        pass


def acquire_pid() -> bool:
    MONITOR_PID_PATH.parent.mkdir(parents=True, exist_ok=True)
    if MONITOR_PID_PATH.exists():
        try:
            old_pid = int(MONITOR_PID_PATH.read_text().strip())
            if old_pid != os.getpid():
                os.kill(old_pid, 0)
                return False
        except (ValueError, ProcessLookupError, PermissionError):
            pass
    _atomic_write(MONITOR_PID_PATH, str(os.getpid()))
    return True


def release_pid():
    try:
        if MONITOR_PID_PATH.exists() and MONITOR_PID_PATH.read_text().strip() == str(os.getpid()):
            MONITOR_PID_PATH.unlink()
    except Exception:
        pass


def get_battery_time() -> tuple[str, str, str]:
    psy = Path("/sys/class/power_supply")
    if not psy.exists():
        return "", "", ""

    for bat in sorted(psy.glob("BAT*")):
        status_file = bat / "status"
        status = status_file.read_text().strip() if status_file.exists() else ""
        capacity_file = bat / "capacity"
        capacity = int(capacity_file.read_text().strip()) if capacity_file.exists() else 0

        if status in ("Full", "Not charging", "") or (status == "Charging" and capacity >= 100):
            return "", "idle", ""

        energy_file = bat / "energy_now"
        energy_full_file = bat / "energy_full"
        power_file = bat / "power_now"
        charge_file = bat / "charge_now"
        charge_full_file = bat / "charge_full"
        current_file = bat / "current_now"

        now, full, rate = 0, 0, 0
        has_energy_power = False
        if energy_file.exists() and power_file.exists():
            try:
                now = int(energy_file.read_text().strip())
                full = int(energy_full_file.read_text().strip()) if energy_full_file.exists() else now
                rate = int(power_file.read_text().strip())
                has_energy_power = True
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
            return "", "idle", ""

        if status == "Discharging":
            hours_float = now / rate
            if hours_float > 50:
                return "", "discharging", ""
            hrs = int(hours_float)
            mins = int((hours_float - hrs) * 60)
            text = "<1m" if (hrs == 0 and mins == 0) else (f"{mins}m" if hrs == 0 else f"{hrs}h {mins:02d}m")
            return text, "discharging", ""
        elif status == "Charging":
            if full <= now:
                return "", "idle", ""
            source = "linear"
            hours_float = (full - now) / rate
            if has_energy_power and estimate_charge_minutes is not None:
                calibrated = estimate_charge_minutes(bat, now, full, rate)
                if calibrated is not None:
                    est_min, _curve_name = calibrated
                    hours_float = est_min / 60.0
                    source = "curve"
            if hours_float > 50:
                return "", "charging", ""
            hrs = int(hours_float)
            mins = int((hours_float - hrs) * 60)
            if hrs == 0 and mins == 0:
                return "", "idle", ""
            text = f"{mins}m" if hrs == 0 else f"{hrs}h {mins:02d}m"
            return text, "charging", source

    return "", "", ""


def cmd_cycle():
    CYCLE_LOCK_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(CYCLE_LOCK_PATH, "a+") as lock_fd:
        # Serialize rapid clicks so transitions never interleave.
        fcntl.flock(lock_fd.fileno(), fcntl.LOCK_EX)
        try:
            gen = bump_gen()
            stop_monitor(wait_sec=1.0)

            curr = get_profile()
            try:
                nxt = ORDER[(ORDER.index(curr) + 1) % len(ORDER)]
            except ValueError:
                nxt = "power-saver"

            if nxt == "ultra-saver":
                if curr not in TARGET_LIMITS:
                    save_stock_limits_once()
                set_ultra_state(False)
                subprocess.run(["powerprofilesctl", "set", "power-saver"], check=False)
                set_boost(False)
                apply_ryzenadj(limits_to_args(TARGET_LIMITS["ultra-saver"]), blocking=True)
                query_smu_metrics(blocking=True)
            elif nxt == "ultra-performance":
                if curr not in TARGET_LIMITS:
                    save_stock_limits_once()
                set_boost(True)
                subprocess.run(["powerprofilesctl", "set", "performance"], check=False)
                set_ultra_state(True)
                apply_ryzenadj(limits_to_args(TARGET_LIMITS["ultra-performance"]), blocking=True)
                query_smu_metrics(blocking=True)
                start_monitor(gen)
            else:
                set_ultra_state(False)
                set_boost(True)
                subprocess.run(["powerprofilesctl", "set", nxt], check=False)
                if curr in TARGET_LIMITS:
                    restore_stock_limits()
                query_smu_metrics(blocking=True)
        finally:
            try:
                fcntl.flock(lock_fd.fileno(), fcntl.LOCK_UN)
            except Exception:
                pass


def cmd_power():
    prof = get_profile()
    boost_on = get_boost()
    time_str, bat_st, bat_src = get_battery_time()
    icon = ICONS.get(prof, "\uf0e7")
    display_text = f"{time_str} {icon}" if time_str else icon

    tooltip_lines = [
        f"Power Profile: {prof}",
        f"CPU Boost: {'On' if boost_on else 'Off'}",
    ]

    overwritten = False
    metrics, age = read_cached_metrics()
    if metrics:
        age_note = f" (cached {int(age)}s ago)" if (age is not None and age >= CACHE_STALE_SEC) else ""
        target = TARGET_LIMITS.get(prof)
        if target:
            drifted = find_drifted(metrics, target)
            if drifted:
                overwritten = True
                tooltip_lines.append(f"Limits: ⚠ Overwritten ({', '.join(drifted[:2])}){age_note}")
            else:
                tooltip_lines.append(f"Limits: ✔ Applied{age_note}")
        else:
            tooltip_lines.append(f"Limits: Stock / PPD managed{age_note}")

        for label, vk, lk, unit in (
            ("STAPM", "stapm-value", "stapm-limit", "W"),
            ("Fast PPT", "fast-value", "fast-limit", "W"),
            ("Slow PPT", "slow-value", "slow-limit", "W"),
            ("CPU Temp", "tctl-value", "tctl-temp", "°C"),
            ("Skin Temp", "apu-skin-value", "apu-skin-temp", "°C"),
        ):
            if lk not in metrics:
                continue
            if vk in metrics:
                tooltip_lines.append(f"  {label}: {metrics[vk]:.1f}{unit} / {metrics[lk]:.0f}{unit}")
            else:
                tooltip_lines.append(f"  {label}: {metrics[lk]:.0f}{unit}")
    else:
        tooltip_lines.append("Limits: No snapshot yet (switch profile to refresh)")

    if prof == "ultra-performance":
        pid = get_monitor_pid()
        tooltip_lines.append(f"Watchdog: Active (PID {pid}, {int(POLL_INTERVAL)}s poll)" if pid else "Watchdog: Stopped")

    if bat_st == "charging" and time_str:
        src_note = " · curve ETA" if bat_src == "curve" else ""
        tooltip_lines.append(f"Battery: Charging ({time_str} to full{src_note})")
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

    print(json.dumps({
        "text": display_text,
        "tooltip": "\n".join(tooltip_lines),
        "class": " ".join(classes),
    }))


def find_hwmons() -> dict[str, Path]:
    result: dict[str, Path] = {}
    base = Path("/sys/class/hwmon")
    if not base.exists():
        return result
    for d in base.iterdir():
        name_file = d / "name"
        if name_file.exists():
            try:
                result[name_file.read_text().strip()] = d
            except Exception:
                pass
    return result


def read_int(path: Path | None) -> int | None:
    if path is None or not path.exists():
        return None
    try:
        return int(path.read_text().strip())
    except Exception:
        return None


def read_temp_c(hwmon: Path | None, filename: str = "temp1_input") -> float | None:
    if hwmon is None:
        return None
    raw = read_int(hwmon / filename)
    return raw / 1000.0 if raw is not None else None


def read_power_w(hwmon: Path | None) -> float | None:
    if hwmon is None:
        return None
    for name in ("power1_average", "power1_input"):
        raw = read_int(hwmon / name)
        if raw is not None:
            return raw / 1_000_000.0
    return None


def cmd_temp():
    """Read live sensors from sysfs/hwmon and body/limit info strictly from cache."""
    hwmons = find_hwmons()
    cpu_temp = (
        read_temp_c(hwmons.get("k10temp"), "temp1_input")
        or read_temp_c(hwmons.get("thinkpad"), "temp1_input")
        or read_temp_c(hwmons.get("acpitz"), "temp1_input")
    )
    gpu_hwmon = hwmons.get("amdgpu")
    gpu_temp = read_temp_c(gpu_hwmon, "temp1_input")
    gpu_power_w = read_power_w(gpu_hwmon)
    nvme_temp = read_temp_c(hwmons.get("nvme"), "temp1_input")
    wifi_temp = read_temp_c(hwmons.get("ath11k_hwmon"), "temp1_input")

    tp = hwmons.get("thinkpad")
    fan1 = read_int(tp / "fan1_input") if tp else None
    fan2 = read_int(tp / "fan2_input") if tp else None

    metrics, age = read_cached_metrics()
    metrics = metrics or {}
    body_val = metrics.get("apu-skin-value")
    body_lim = metrics.get("apu-skin-temp")
    core_lim = metrics.get("tctl-temp")
    core_val = cpu_temp if cpu_temp is not None else metrics.get("tctl-value")
    stapm_val, stapm_lim = metrics.get("stapm-value"), metrics.get("stapm-limit")
    fast_val, fast_lim = metrics.get("fast-value"), metrics.get("fast-limit")
    slow_val, slow_lim = metrics.get("slow-value"), metrics.get("slow-limit")

    css_class = "normal"
    reasons = []
    if body_val is not None and body_lim is not None and body_lim > 0:
        margin = body_lim - body_val
        if margin <= 0.5:
            css_class = "critical"
            reasons.append(f"body {body_val:.1f}°C ≥ {body_lim:.0f}°C")
        elif margin <= 3.0:
            css_class = "warning"
            reasons.append(f"body headroom {margin:.1f}°C")
    if core_val is not None and core_lim is not None and core_lim > 0:
        margin = core_lim - core_val
        if margin <= 1.0:
            css_class = "critical"
            reasons.append(f"CPU {core_val:.1f}°C ≥ {core_lim:.0f}°C")
        elif margin <= 5.0:
            if css_class != "critical":
                css_class = "warning"
            reasons.append(f"CPU headroom {margin:.1f}°C")

    if css_class == "critical":
        state_label = f"⚠ Throttling ({', '.join(reasons)})"
    elif css_class == "warning":
        state_label = f"⚠ Near limit ({', '.join(reasons)})"
    else:
        state_label = "✔ Normal"

    display_temp = f"{cpu_temp:.0f}°C" if cpu_temp is not None else "N/A"
    age_note = f" (cached {int(age)}s ago)" if (age is not None and age >= CACHE_STALE_SEC) else ""
    lines = [f"Thermal Status: {state_label}"]

    if body_val is not None and body_lim is not None:
        lines.append(f"Body / Skin (STT): {body_val:.1f}°C / {body_lim:.0f}°C ({body_lim - body_val:+.1f}°C){age_note}")
    elif body_val is not None:
        lines.append(f"Body / Skin (STT): {body_val:.1f}°C{age_note}")

    if core_val is not None and core_lim is not None:
        lines.append(f"CPU (Tctl): {core_val:.1f}°C / {core_lim:.0f}°C")
    elif cpu_temp is not None:
        lines.append(f"CPU (Tctl): {cpu_temp:.1f}°C")

    if gpu_temp is not None:
        lines.append(f"GPU (edge): {gpu_temp:.1f}°C")
    if gpu_power_w is not None:
        lines.append(f"APU Power (PPT): {gpu_power_w:.1f}W")
    if nvme_temp is not None:
        lines.append(f"NVMe: {nvme_temp:.1f}°C")
    if wifi_temp is not None:
        lines.append(f"Wi-Fi: {wifi_temp:.1f}°C")

    if fan1 is not None or fan2 is not None:
        parts = [f"{rpm} RPM" for rpm in (fan1, fan2) if rpm is not None]
        lines.append(f"Fans: {' / '.join(parts)}")

    if stapm_val is not None and stapm_lim is not None:
        ppt_parts = [f"STAPM {stapm_val:.1f}/{stapm_lim:.0f}W"]
        if fast_val is not None and fast_lim is not None:
            ppt_parts.append(f"Fast {fast_val:.1f}/{fast_lim:.0f}W")
        if slow_val is not None and slow_lim is not None:
            ppt_parts.append(f"Slow {slow_val:.1f}/{slow_lim:.0f}W")
        lines.append(f"Limits: {' · '.join(ppt_parts)}{age_note}")

    print(json.dumps({
        "text": f"{display_temp} \uf2c9",
        "tooltip": "\n".join(lines),
        "class": css_class,
    }))


def _is_still_ultra(expected_gen: int) -> bool:
    if _stop or read_gen() != expected_gen:
        return False
    return get_ultra_state() and get_base_profile() == "performance"


def cmd_monitor(expected_gen: int | None = None):
    signal.signal(signal.SIGTERM, _handle_stop)
    signal.signal(signal.SIGINT, _handle_stop)

    if expected_gen is None:
        expected_gen = read_gen()

    if not acquire_pid():
        return

    target = TARGET_LIMITS["ultra-performance"]
    ultra_args = limits_to_args(target)

    try:
        consecutive_failures = 0
        last_reapply = 0.0

        while _is_still_ultra(expected_gen):
            if not _sleep_interruptible(POLL_INTERVAL, expected_gen=expected_gen):
                break
            if not _is_still_ultra(expected_gen):
                break

            # Non-blocking SMU query so we skip if a profile switch is in progress.
            metrics = query_smu_metrics(blocking=False)
            if metrics is None:
                continue

            drifted = find_drifted(metrics, target)
            if not drifted:
                consecutive_failures = 0
                continue

            cooldown = min(MAX_BACKOFF, MIN_COOLDOWN * (2 ** consecutive_failures))
            since_last = time.monotonic() - last_reapply
            if last_reapply > 0 and since_last < cooldown:
                continue

            summary = ", ".join(drifted[:3])
            if len(drifted) > 3:
                summary += f" (+{len(drifted) - 3} more)"
            notify(
                "⚠️ RyzenAdj limits overwritten",
                f"{summary}\n⏳ Waiting {int(REAPPLY_DELAY)}s before reapplying.",
                urgency="normal",
                icon="dialog-warning",
            )

            if not _sleep_interruptible(REAPPLY_DELAY, expected_gen=expected_gen):
                break
            if not _is_still_ultra(expected_gen):
                break

            ok = apply_ryzenadj(ultra_args, blocking=False)
            last_reapply = time.monotonic()

            if not _sleep_interruptible(1.0, expected_gen=expected_gen):
                break
            if not _is_still_ultra(expected_gen):
                break

            after = query_smu_metrics(blocking=False)
            remaining = find_drifted(after, target) if after else []

            if ok and after and not remaining:
                consecutive_failures = 0
                notify(
                    "🔥 RyzenAdj limits reapplied",
                    "Ultra-performance limits restored (40W / 40W / 35W, 90°C).",
                    urgency="low",
                    icon="power-profile-performance-symbolic",
                )
            else:
                consecutive_failures += 1
                next_wait = int(min(MAX_BACKOFF, MIN_COOLDOWN * (2 ** consecutive_failures)))
                notify(
                    "🚨 RyzenAdj reapply issue",
                    f"Limits still drifted after reapply. Backing off for {next_wait}s.",
                    urgency="critical",
                    icon="dialog-error",
                    timeout_ms=6000,
                )
    finally:
        release_pid()


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else "power"
    if cmd == "power":
        cmd_power()
    elif cmd == "temp":
        cmd_temp()
    elif cmd in ("cycle", "next"):
        cmd_cycle()
    elif cmd == "monitor":
        gen = int(sys.argv[2]) if len(sys.argv) > 2 else None
        cmd_monitor(gen)
    else:
        print(f"Usage: {sys.argv[0]} [power|temp|cycle|monitor]", file=sys.stderr)
        sys.exit(2)


if __name__ == "__main__":
    main()
