#!/usr/bin/env bash
set -euo pipefail

action="${1:-play-pause}"

pick_player() {
  local p status paused=""
  while IFS=$'\t' read -r p status; do
    [ -z "$p" ] && continue
    if [ "$status" = "Playing" ]; then
      echo "$p"
      return 0
    elif [ "$status" = "Paused" ] && [ -z "$paused" ]; then
      paused="$p"
    fi
  done < <(playerctl -a metadata --format '{{playerName}}\t{{status}}' 2>/dev/null || true)

  if [ -n "$paused" ]; then
    echo "$paused"
    return 0
  fi
  return 1
}

if player=$(pick_player); then
  exec playerctl -p "$player" "$action"
else
  exec playerctl "$action"
fi
