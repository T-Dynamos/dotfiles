#!/usr/bin/env python3
import html
import json
import subprocess


def main():
    try:
        res = subprocess.run(
            ["playerctl", "-a", "metadata", "--format", "{{status}}\t{{title}}\t{{artist}}\t{{playerName}}"],
            capture_output=True,
            text=True,
            timeout=1,
        )
    except Exception:
        print(json.dumps({"text": ""}))
        return

    chosen = None
    for line in res.stdout.splitlines():
        parts = line.split("\t")
        if len(parts) < 4:
            continue
        status, title, artist, player = parts[0], parts[1], parts[2], parts[3]
        if status == "Playing":
            chosen = (status, title, artist, player)
            break
        if status == "Paused" and chosen is None:
            chosen = (status, title, artist, player)

    if not chosen:
        print(json.dumps({"text": ""}))
        return

    status, title, artist, player = chosen
    title_trim = (title[:23] + "…") if len(title) > 24 else (title or "Unknown")
    esc_title = html.escape(title_trim)

    if status == "Playing":
        text = f"{esc_title} 󰏤"
        cls = "playing"
    else:
        text = f"<i>{esc_title}</i> 󰐊"
        cls = "paused"

    tooltip = f"{player} ({status})\n{title} - {artist}\n\nClick: Play/Pause\nScroll: Next/Prev"
    print(json.dumps({"text": text, "class": cls, "tooltip": tooltip}))


if __name__ == "__main__":
    main()
