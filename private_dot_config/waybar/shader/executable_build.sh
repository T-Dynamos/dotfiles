#!/usr/bin/env bash
set -euo pipefail

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
XDG_SHELL_XML="/usr/share/wayland-protocols/stable/xdg-shell/xdg-shell.xml"
LAYER_XML="/usr/share/wlr-protocols/unstable/wlr-layer-shell-unstable-v1.xml"

if [ ! -f "$LAYER_XML" ]; then
  LAYER_XML="$DIR/wlr-layer-shell-unstable-v1.xml"
fi

wayland-scanner client-header "$XDG_SHELL_XML" "$DIR/xdg-shell-client-protocol.h"
wayland-scanner private-code "$XDG_SHELL_XML" "$DIR/xdg-shell-protocol.c"
wayland-scanner client-header "$LAYER_XML" "$DIR/wlr-layer-shell-unstable-v1-client-protocol.h"
wayland-scanner private-code "$LAYER_XML" "$DIR/wlr-layer-shell-unstable-v1-protocol.c"

gcc -O2 -Wall -Wextra -pthread \
  "$DIR/bar-shader.c" \
  "$DIR/xdg-shell-protocol.c" \
  "$DIR/wlr-layer-shell-unstable-v1-protocol.c" \
  -o "$DIR/bar-shader" \
  $(pkg-config --cflags --libs wayland-client wayland-egl egl glesv2 libpulse-simple) \
  -lm

echo "Built $DIR/bar-shader"
