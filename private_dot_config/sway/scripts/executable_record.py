#!/usr/bin/env python3
import datetime
from pathlib import Path
import subprocess
import sys
import time

MODE_NAME = "󰑊 Audio: [y] Mic+Sys  [o] Sys  [n] None"


def is_recording():
    return subprocess.run(
        ["pgrep", "-f", "^gpu-screen-recorder"],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    ).returncode == 0


def toggle():
    if is_recording():
        subprocess.run(["pkill", "-SIGINT", "-f", "^gpu-screen-recorder"], check=False)
        time.sleep(0.2)
        subprocess.run(["pkill", "-RTMIN+12", "waybar"], check=False)
    else:
        subprocess.run(["swaymsg", f'mode "{MODE_NAME}"'], check=False)


def start(audio_mode):
    res = subprocess.run(["slurp", "-f", "%wx%h+%x+%y"], capture_output=True, text=True)
    region = res.stdout.strip()
    if res.returncode != 0 or not region:
        return

    out = Path.home() / "Videos" / f"{datetime.datetime.now():%Y-%m-%d_%H-%M-%S}.mp4"
    cmd = ["gpu-screen-recorder", "-w", region, "-c", "mp4"]
    if audio_mode == "sys":
        cmd += ["-a", "default_output"]
    elif audio_mode == "mic":
        cmd += ["-a", "default_output|default_input"]
    cmd += ["-o", str(out)]

    subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    time.sleep(0.1)
    subprocess.run(["pkill", "-RTMIN+12", "waybar"], check=False)


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else "toggle"
    if cmd == "toggle":
        toggle()
    elif cmd == "start":
        start(sys.argv[2] if len(sys.argv) > 2 else "none")


if __name__ == "__main__":
    main()
