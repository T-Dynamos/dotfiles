#!/usr/bin/env python3
"""
temperature.py: Dynamic CPU/Body/System temperature module for Waybar.

Replaces the static hwmon-path temperature module so shifting hwmon indices
never break it, and adds Body/Skin (STT APU) temp, throttle headroom, GPU,
NVMe, Wi-Fi, and fan speeds to the hover tooltip.
"""
import json
from pathlib import Path
import re
import subprocess
import time

RYZENADJ_BIN = "/usr/local/bin/ryzenadj"
STATUS_CACHE_PATH = Path.home() / ".cache" / "ryzenadj-status.json"
STATUS_CACHE_TTL = 3.0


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


def read_ryzenadj_metrics() -> dict[str, float] | None:
    if STATUS_CACHE_PATH.exists():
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


def main():
    hwmons = find_hwmons()

    cpu_temp = (
        read_temp_c(hwmons.get("k10temp"), "temp1_input")
        or read_temp_c(hwmons.get("thinkpad"), "temp1_input")
        or read_temp_c(hwmons.get("acpitz"), "temp1_input")
    )
    gpu_temp = read_temp_c(hwmons.get("amdgpu"), "temp1_input")
    nvme_temp = read_temp_c(hwmons.get("nvme"), "temp1_input")
    wifi_temp = read_temp_c(hwmons.get("ath11k_hwmon"), "temp1_input")

    tp = hwmons.get("thinkpad")
    fan1 = read_int(tp / "fan1_input") if tp else None
    fan2 = read_int(tp / "fan2_input") if tp else None

    metrics = read_ryzenadj_metrics() or {}
    body_val = metrics.get("apu-skin-value")
    body_lim = metrics.get("apu-skin-temp")
    core_val = metrics.get("tctl-value", cpu_temp)
    core_lim = metrics.get("tctl-temp")
    stapm_val = metrics.get("stapm-value")
    stapm_lim = metrics.get("stapm-limit")
    fast_val = metrics.get("fast-value")
    fast_lim = metrics.get("fast-limit")
    slow_val = metrics.get("slow-value")
    slow_lim = metrics.get("slow-limit")

    # Determine thermal/throttle state (body/skin temp is the primary trigger).
    state_label = "✔ Normal"
    css_class = "normal"
    reasons = []
    if body_val is not None and body_lim is not None and body_lim > 0:
        margin = body_lim - body_val
        if margin <= 0.5:
            css_class = "critical"
            reasons.append(f"body {body_val:.1f}°C ≥ {body_lim:.0f}°C")
        elif margin <= 3.0:
            if css_class != "critical":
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

    display_temp = f"{cpu_temp:.0f}°C" if cpu_temp is not None else "N/A"
    lines = [f"Thermal Status: {state_label}"]

    if body_val is not None and body_lim is not None:
        margin = body_lim - body_val
        lines.append(f"Body / Skin (STT): {body_val:.1f}°C / {body_lim:.0f}°C ({margin:+.1f}°C)")
    elif body_val is not None:
        lines.append(f"Body / Skin (STT): {body_val:.1f}°C")

    if core_val is not None and core_lim is not None:
        lines.append(f"CPU (Tctl): {core_val:.1f}°C / {core_lim:.0f}°C")
    elif cpu_temp is not None:
        lines.append(f"CPU (Tctl): {cpu_temp:.1f}°C")

    if gpu_temp is not None:
        lines.append(f"GPU (edge): {gpu_temp:.1f}°C")
    if nvme_temp is not None:
        lines.append(f"NVMe: {nvme_temp:.1f}°C")
    if wifi_temp is not None:
        lines.append(f"Wi-Fi: {wifi_temp:.1f}°C")

    if fan1 is not None or fan2 is not None:
        parts = []
        if fan1 is not None:
            parts.append(f"{fan1} RPM")
        if fan2 is not None:
            parts.append(f"{fan2} RPM")
        lines.append(f"Fans: {' / '.join(parts)}")

    if stapm_val is not None and stapm_lim is not None:
        ppt_parts = [f"STAPM {stapm_val:.1f}/{stapm_lim:.0f}W"]
        if fast_val is not None and fast_lim is not None:
            ppt_parts.append(f"Fast {fast_val:.1f}/{fast_lim:.0f}W")
        if slow_val is not None and slow_lim is not None:
            ppt_parts.append(f"Slow {slow_val:.1f}/{slow_lim:.0f}W")
        lines.append(f"Power: {' · '.join(ppt_parts)}")

    out = {
        "text": f"{display_temp} ",
        "tooltip": "\n".join(lines),
        "class": css_class,
    }
    print(json.dumps(out))


if __name__ == "__main__":
    main()
