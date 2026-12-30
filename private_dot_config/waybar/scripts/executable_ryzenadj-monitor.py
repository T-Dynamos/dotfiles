#!/usr/bin/env python3
"""
ryzenadj-monitor.py: Background watchdog for Waybar ultra-performance mode.

Monitors active ryzenadj limits via `ryzenadj -i`. If the EC overwrites them:
  1. Sends a desktop notification.
  2. Waits REAPPLY_DELAY seconds (verifying ultra-performance is still active).
  3. Reapplies ULTRA_RYZENADJ_ARGS and sends a confirmation notification.
  4. Applies cooldown + exponential backoff on repeated failures to avoid loops.

Exits cleanly on SIGTERM/SIGINT or whenever ultra-performance mode is turned off.
"""
import os
from pathlib import Path
import re
import signal
import subprocess
import sys
import time

RYZENADJ_BIN = "/usr/local/bin/ryzenadj"
ULTRA_STATE_PATH = Path.home() / ".cache" / "ryzenadj-ultra"
PID_PATH = Path.home() / ".cache" / "ryzenadj-monitor.pid"
PPD_STATE_PATH = Path("/var/lib/power-profiles-daemon/state.ini")

EXPECTED_LIMITS = {
    "stapm-limit": 40.0,
    "fast-limit": 40.0,
    "slow-limit": 35.0,
    "tctl-temp": 90.0,
    "apu-skin-temp": 48.0,
}
ULTRA_RYZENADJ_ARGS = [f"--{k}={int(v * 1000) if 'limit' in k else int(v)}" for k, v in EXPECTED_LIMITS.items()]

TOLERANCE = 0.5
POLL_INTERVAL = 5.0
REAPPLY_DELAY = 3.0
MIN_COOLDOWN = 15.0
MAX_BACKOFF = 60.0

_stop = False


def _handle_stop(signum, frame):
    global _stop
    _stop = True


def _sleep_interruptible(seconds: float) -> bool:
    """Sleep in short slices. Returns False if interrupted by stop signal."""
    deadline = time.monotonic() + seconds
    while not _stop:
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            return True
        time.sleep(min(0.25, remaining))
    return False


NOTIFY_EXPIRE_MS = 4000
NOTIFY_REPLACE_ID = 91042


def notify(title: str, body: str, urgency: str = "normal", icon: str = "utilities-system-monitor", timeout_ms: int = NOTIFY_EXPIRE_MS):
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


def is_ultra_performance_active() -> bool:
    try:
        if ULTRA_STATE_PATH.read_text().strip() != "1":
            return False
    except Exception:
        return False

    if PPD_STATE_PATH.exists():
        try:
            for line in PPD_STATE_PATH.read_text().splitlines():
                if line.startswith("Profile="):
                    return line.split("=", 1)[1].strip() == "performance"
        except Exception:
            pass
    return True


def read_limits() -> dict[str, float] | None:
    if not Path(RYZENADJ_BIN).exists():
        return None
    try:
        res = subprocess.run(
            ["sudo", "-n", RYZENADJ_BIN, "-i"],
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
    except Exception:
        return None
    if res.returncode != 0:
        return None

    limits: dict[str, float] = {}
    for line in res.stdout.splitlines():
        m = re.match(r"^\|\s*[^|]+\|\s*([0-9]+(?:\.[0-9]+)?)\s*\|\s*([a-z0-9-]+)\s*\|$", line)
        if m:
            param = m.group(2).strip()
            if param in EXPECTED_LIMITS:
                limits[param] = float(m.group(1))
    return limits if limits else None


def find_drifted(limits: dict[str, float]) -> list[str]:
    drifted = []
    for key, target in EXPECTED_LIMITS.items():
        if key not in limits:
            continue
        actual = limits[key]
        if abs(actual - target) > TOLERANCE:
            unit = "°C" if "temp" in key else "W"
            drifted.append(f"{key}: {actual:.0f}{unit} (want {target:.0f}{unit})")
    return drifted


def apply_ultra_limits() -> bool:
    try:
        res = subprocess.run(
            ["sudo", "-n", RYZENADJ_BIN, *ULTRA_RYZENADJ_ARGS],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=5,
            check=False,
        )
        return res.returncode == 0
    except Exception:
        return False


def acquire_pid() -> bool:
    PID_PATH.parent.mkdir(parents=True, exist_ok=True)
    if PID_PATH.exists():
        try:
            old_pid = int(PID_PATH.read_text().strip())
            if old_pid != os.getpid():
                os.kill(old_pid, 0)
                # Existing live monitor is already running.
                return False
        except (ValueError, ProcessLookupError, PermissionError):
            pass
    PID_PATH.write_text(str(os.getpid()))
    return True


def release_pid():
    try:
        if PID_PATH.exists() and PID_PATH.read_text().strip() == str(os.getpid()):
            PID_PATH.unlink()
    except Exception:
        pass


def main():
    signal.signal(signal.SIGTERM, _handle_stop)
    signal.signal(signal.SIGINT, _handle_stop)

    if not acquire_pid():
        return

    try:
        consecutive_failures = 0
        last_reapply = 0.0

        while not _stop:
            if not is_ultra_performance_active():
                break

            limits = read_limits()
            if limits is None:
                if not _sleep_interruptible(POLL_INTERVAL):
                    break
                continue

            drifted = find_drifted(limits)
            if not drifted:
                consecutive_failures = 0
                if not _sleep_interruptible(POLL_INTERVAL):
                    break
                continue

            # Enforce cooldown so rapid EC resets cannot trigger a tight loop.
            cooldown = min(MAX_BACKOFF, MIN_COOLDOWN * (2 ** consecutive_failures))
            since_last = time.monotonic() - last_reapply
            if last_reapply > 0 and since_last < cooldown:
                if not _sleep_interruptible(min(POLL_INTERVAL, cooldown - since_last)):
                    break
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

            if not _sleep_interruptible(REAPPLY_DELAY):
                break
            if not is_ultra_performance_active():
                break

            ok = apply_ultra_limits()
            last_reapply = time.monotonic()

            if not _sleep_interruptible(1.0):
                break

            after = read_limits()
            remaining = find_drifted(after) if after else []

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

            if not _sleep_interruptible(POLL_INTERVAL):
                break
    finally:
        release_pid()


if __name__ == "__main__":
    main()
