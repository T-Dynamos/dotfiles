#!/usr/bin/env bash
set -euo pipefail

SHADER_DIR="$HOME/.config/waybar/shader"
MODE_FILE="$SHADER_DIR/mode"
COLORS_FILE="$SHADER_DIR/colors.conf"
STYLE_CSS="$HOME/.config/waybar/style.css"

curr=1
if [ -f "$MODE_FILE" ]; then
  curr=$(cat "$MODE_FILE" 2>/dev/null || echo 1)
fi
[[ "$curr" =~ ^[0-3]$ ]] || curr=1
next=$(( (curr + 1) % 4 ))
echo "$next" > "$MODE_FILE"

surface="#050F1A"
if [ -f "$COLORS_FILE" ]; then
  val=$(grep '^surface=' "$COLORS_FILE" | cut -d= -f2 || true)
  [ -n "$val" ] && surface="$val"
fi

if [ "$next" -eq 0 ]; then
  bg="$surface"
  label="Normal (Solid / Empty Transparent)"
else
  bg="transparent"
  case "$next" in
    1) label="Liquid Wallpaper" ;;
    2) label="Frosted Audio Glass" ;;
    3) label="Refractive Aurora" ;;
  esac
fi

# Update window#waybar background-color cleanly and reload Waybar CSS
python3 - "$STYLE_CSS" "$bg" <<'PY'
import re, sys
from pathlib import Path
p = Path(sys.argv[1])
bg = sys.argv[2]
txt = p.read_text()
txt = re.sub(
    r'(window#waybar\s*\{\s*background-color:\s*)([^;]+)(;)',
    rf'\g<1>{bg}\3',
    txt,
    count=1,
)
p.write_text(txt)
PY

pkill -USR2 -x waybar || true
pkill -USR2 -x bar-shader || true
notify-send -a "Bar Shader" -t 1800 "Waybar Shader" "Mode: $label" 2>/dev/null || true
