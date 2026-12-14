#!/usr/bin/env python3
"""
Waybar custom/clock module with a 3-month (prev, current, next) calendar tooltip.
Supports click-to-toggle between standard and detailed date/time formats.
"""
import calendar
from datetime import datetime
import html
import json
from pathlib import Path
import sys

ALT_STATE_FILE = Path("/tmp/waybar-clock-alt")


def shift_month(year: int, month: int, delta: int) -> tuple[int, int]:
    """Return (year, month) shifted by delta months."""
    total = year * 12 + (month - 1) + delta
    return total // 12, (total % 12) + 1


def format_month_lines(year: int, month: int, highlight_day: int | None = None) -> list[str]:
    """Return 8 fixed-width (20-char) Pango-safe lines for a single month."""
    cal = calendar.Calendar(firstweekday=6)  # Sunday first, matching `cal`
    header = f"{calendar.month_name[month]} {year}".center(20)
    weekdays = "Su Mo Tu We Th Fr Sa"
    lines = [
        f"<b>{html.escape(header)}</b>",
        f"<span alpha='70%'>{weekdays}</span>",
    ]

    for week in cal.monthdayscalendar(year, month):
        cells = []
        for day in week:
            if day == 0:
                cells.append("  ")
            elif highlight_day is not None and day == highlight_day:
                cells.append(f"<b><span color='#63D3FF' underline='single'>{day:2d}</span></b>")
            else:
                cells.append(f"{day:2d}")
        lines.append(" ".join(cells))

    while len(lines) < 8:
        lines.append(" " * 20)
    return lines


def build_three_month_tooltip(now: datetime) -> str:
    """Build a 3-column Pango <tt> calendar for prev, current, and next month."""
    prev_y, prev_m = shift_month(now.year, now.month, -1)
    next_y, next_m = shift_month(now.year, now.month, 1)

    cols = [
        format_month_lines(prev_y, prev_m),
        format_month_lines(now.year, now.month, highlight_day=now.day),
        format_month_lines(next_y, next_m),
    ]
    rows = ["   ".join(row) for row in zip(*cols)]
    return "<tt>" + "\n".join(rows) + "</tt>"


def main() -> None:
    if len(sys.argv) > 1 and sys.argv[1] == "toggle":
        if ALT_STATE_FILE.exists():
            ALT_STATE_FILE.unlink(missing_ok=True)
        else:
            ALT_STATE_FILE.write_text("1")
        return

    now = datetime.now()
    if ALT_STATE_FILE.exists():
        text = now.strftime("%a, %d %b %Y, %I:%M:%S %p") + " "
    else:
        text = now.strftime("%a %d %b, %I:%M %p") + " "

    payload = {
        "text": text,
        "tooltip": build_three_month_tooltip(now),
    }
    print(json.dumps(payload), flush=True)


if __name__ == "__main__":
    main()
