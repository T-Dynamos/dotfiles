#!/usr/bin/env python3
import subprocess
import sys
import time


def pick_player():
    res = subprocess.run(
        ["playerctl", "-a", "metadata", "--format", "{{playerName}}|{{status}}"],
        capture_output=True,
        text=True,
    )
    paused = None
    for line in res.stdout.splitlines():
        if "|" not in line:
            continue
        player, status = line.split("|", 1)
        if status == "Playing":
            return player
        if status == "Paused" and paused is None:
            paused = player
    return paused


def main():
    action = sys.argv[1] if len(sys.argv) > 1 else "play-pause"
    player = pick_player()
    cmd = ["playerctl", "-p", player, action] if player else ["playerctl", action]
    subprocess.run(cmd, check=False)
    time.sleep(0.06)
    subprocess.run(["pkill", "-RTMIN+13", "waybar"], stderr=subprocess.DEVNULL, check=False)


if __name__ == "__main__":
    main()
