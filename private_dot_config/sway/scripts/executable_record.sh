#!/usr/bin/env bash
set -euo pipefail

MODE_NAME='󰑊 Audio: [y] Mic+Sys  [o] Sys  [n] None'

case "${1:-toggle}" in
  toggle)
    if pgrep -f '^gpu-screen-recorder' >/dev/null; then
      pkill -SIGINT -f '^gpu-screen-recorder' || true
      sleep 0.2
      pkill -RTMIN+12 waybar || true
    else
      swaymsg "mode \"$MODE_NAME\""
    fi
    ;;
  start)
    region=$(slurp -f '%wx%h+%x+%y') || exit 0
    out="$HOME/Videos/$(date +%Y-%m-%d_%H-%M-%S).mp4"
    case "${2:-none}" in
      none)
        gpu-screen-recorder -w "$region" -c mp4 -o "$out" &
        ;;
      sys)
        gpu-screen-recorder -w "$region" -c mp4 -a default_output -o "$out" &
        ;;
      mic)
        gpu-screen-recorder -w "$region" -c mp4 -a 'default_output|default_input' -o "$out" &
        ;;
    esac
    sleep 0.1
    pkill -RTMIN+12 waybar || true
    ;;
esac
